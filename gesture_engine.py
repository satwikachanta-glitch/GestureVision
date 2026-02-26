import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import numpy as np
import pyautogui
import time
import math
from PyQt6.QtCore import QThread, pyqtSignal

# Set PyAutoGUI settings
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0 # Remove delay

# ---------------------------------------------------------
# Filters for Smoothing
# ---------------------------------------------------------
class OneEuroFilter:
    def __init__(self, mincutoff=1.0, beta=0.0, dcutoff=1.0, freq=30):
        self.freq = freq
        self.mincutoff = mincutoff
        self.beta = beta
        self.dcutoff = dcutoff
        self.x_prev = None
        self.dx_prev = None
        self.t_prev = None

    def alpha(self, cutoff):
        te = 1.0 / self.freq
        tau = 1.0 / (2 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / te)

    def __call__(self, t, x):
        if self.t_prev is None:
            self.x_prev = x
            self.dx_prev = np.zeros_like(x)
            self.t_prev = t
            return x

        te = t - self.t_prev
        self.freq = 1.0 / te if te > 0 else 30

        # The filtered derivative of the signal.
        edx = (x - self.x_prev) / te if te > 0 else np.zeros_like(x)
        alpha_d = self.alpha(self.dcutoff)
        dx = self.dx_prev + alpha_d * (edx - self.dx_prev)

        # The filtered signal.
        cutoff = self.mincutoff + self.beta * np.linalg.norm(dx)
        alpha_x = self.alpha(cutoff)
        x_filtered = self.x_prev + alpha_x * (x - self.x_prev)

        self.x_prev = x_filtered
        self.dx_prev = dx
        self.t_prev = t

        return x_filtered

# ---------------------------------------------------------
# Core Engine Worker
# ---------------------------------------------------------
class CameraWorker(QThread):
    # Signals to communicate with the UI thread
    # skeleton_image (RGB bytes), active_mode (str), value (float, optional)
    frame_ready = pyqtSignal(np.ndarray, str, float)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.running = True
        
        # Output info
        self.screen_w, self.screen_h = pyautogui.size()
        
        # Audio / Volume Setup
        try:
            from pycaw.pycaw import AudioUtilities
            devices = AudioUtilities.GetSpeakers()
            self.volume_interface = devices.EndpointVolume
            self.vol_range = self.volume_interface.GetVolumeRange() # (-65.25, 0.0, 0.03125)
            self.min_vol, self.max_vol = self.vol_range[0], self.vol_range[1]
        except Exception as e:
            print(f"Volume init error: {e}")
            self.volume_interface = None
            
        # Smoothing Filter
        self.mouse_filter = OneEuroFilter(mincutoff=0.004, beta=0.7)
        
        # State variables
        self.last_screenshot_time = 0
        self.last_scroll_y = None
        self.last_click_time = 0
        
        # Hand Landmarks Reference
        self.mp_hands_connections = vision.HandLandmarksConnections.HAND_CONNECTIONS
        
    def run(self):
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 60)
        
        base_options = python.BaseOptions(model_asset_path='hand_landmarker.task')
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=2,
            running_mode=vision.RunningMode.VIDEO,
            min_hand_detection_confidence=0.7,
            min_hand_presence_confidence=0.7,
            min_tracking_confidence=0.7)
            
        with vision.HandLandmarker.create_from_options(options) as landmarker:
            
            while self.running:
                success, image = cap.read()
                if not success:
                    continue
                
                # Flip for mirror effect and convert color
                image = cv2.flip(image, 1)
                image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                
                # Create a blank black image for the UI skeleton
                skeleton_canvas = np.zeros((480, 640, 3), dtype=np.uint8)
                
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_rgb)
                # Ensure monotonic timestamp for MediaPipe Video mode
                frame_timestamp_ms = int(time.time() * 1000)
                if hasattr(self, 'last_ts') and frame_timestamp_ms <= self.last_ts:
                    frame_timestamp_ms = self.last_ts + 1
                self.last_ts = frame_timestamp_ms
                
                try:
                    results = landmarker.detect_for_video(mp_image, frame_timestamp_ms)
                except Exception as e:
                    print(f"MediaPipe detection error: {e}")
                    continue
                
                active_mode = "None"
                action_value = 0.0
                
                if results.hand_landmarks and results.handedness:
                    left_hand = None
                    right_hand = None
                    
                    for hand_landmarks, handedness in zip(results.hand_landmarks, results.handedness):
                        self.draw_neon_skeleton(skeleton_canvas, hand_landmarks)
                        
                        # Because we flip the image horizontally (mirror), a physical Right hand 
                        # looks like a Left hand to MediaPipe, and vice versa.
                        label = handedness[0].category_name
                        if label == "Left":
                            right_hand = hand_landmarks
                        elif label == "Right":
                            left_hand = hand_landmarks
                            
                    # Process logic
                    active_mode, action_value = self.detect_gesture(left_hand, right_hand)
                
                # Emit the skeleton frame instead of the webcam feed
                self.frame_ready.emit(skeleton_canvas, active_mode, action_value)
                
        cap.release()
        
    def draw_neon_skeleton(self, img, landmarks):
        """Draws a neon cyan skeleton on the image"""
        h, w, c = img.shape
        connections = self.mp_hands_connections
        
        # Draw Connections
        for connection in connections:
            start_idx = connection.start
            end_idx = connection.end
            try:
                pt1 = (int(landmarks[start_idx].x * w), int(landmarks[start_idx].y * h))
                pt2 = (int(landmarks[end_idx].x * w), int(landmarks[end_idx].y * h))
                
                # Draw thicker line with blur for glow effect
                cv2.line(img, pt1, pt2, (255, 255, 0), 4) # Cyan is (0, 255, 255) in RGB, but OpenCV draws in BGR natively?
                # Actually wait, `skeleton_canvas` is RGB but OpenCV functions expect the color tuple in the format of the image. 
                # Since image is RGB, Cyan is (0, 255, 255)
                cv2.line(img, pt1, pt2, (0, 255, 255), 2)
            except IndexError:
                pass
                
        # Draw Dots
        for lm in landmarks:
            cx, cy = int(lm.x * w), int(lm.y * h)
            cv2.circle(img, (cx, cy), 4, (0, 200, 255), cv2.FILLED)
            
    def get_finger_states(self, landmarks):
        """Returns a list of 5 booleans representing if each finger is open ([Thumb, Index, Middle, Ring, Pinky])"""
        states = []
        try:
            # Thumb
            pinky_mcp_x = landmarks[17].x
            thumb_tip_x = landmarks[4].x
            thumb_ip_x = landmarks[3].x
            
            # Distance from wrist for thumb
            wrist = landmarks[0]
            thumb_tip = landmarks[4]
            thumb_cmc = landmarks[1]
            dist_tip = math.hypot(thumb_tip.x - wrist.x, thumb_tip.y - wrist.y)
            dist_cmc = math.hypot(thumb_cmc.x - wrist.x, thumb_cmc.y - wrist.y)
            states.append(dist_tip > dist_cmc * 1.5) # Thumb open threshold
            
            # Other fingers (Tip y < PIP y means finger is up)
            tips = [8, 12, 16, 20]
            pips = [6, 10, 14, 18]
            
            for tip, pip in zip(tips, pips):
                states.append(landmarks[tip].y < landmarks[pip].y)
                
        except IndexError:
            return [False, False, False, False, False]
            
        return states
        
    def get_distance(self, p1, p2):
        return math.hypot(p1.x - p2.x, p1.y - p2.y)

    def detect_gesture(self, left_hand, right_hand):
        """
        Split-Hand Gesture Detection State Machine
        Returns (active_mode_string, action_value)
        """
        active_mode = "None"
        action_value = 0.0
        current_time = time.time()
        
        try:
            # ---------------------------------------------------------
            # PRIORITY 1: SCREENSHOT (Two Hands)
            # Both hands doing the "Peace" sign (Index + Middle open) OR both fists
            # ---------------------------------------------------------
            if left_hand and right_hand:
                lf = self.get_finger_states(left_hand)
                rf = self.get_finger_states(right_hand)
                
                def is_peace(f):
                    t, idx, mid, r, p = f
                    return idx and mid and not r and not p
                    
                def is_fist(f):
                    t, idx, mid, r, p = f
                    return not idx and not mid and not r and not p
                    
                if (is_peace(lf) and is_peace(rf)) or (is_fist(lf) and is_fist(rf)):
                    if current_time - self.last_screenshot_time > 2.0:
                        self.last_screenshot_time = current_time
                        pyautogui.screenshot(f'screenshot_{int(current_time)}.png')
                        return "Screenshot", 1.0
                    return "Screenshot", 0.0

            # ---------------------------------------------------------
            # PRIORITY 2: VOLUME CONTROL (Left Hand)
            # Thumb and Index extended (L-shape), map distance to volume
            # ---------------------------------------------------------
            if left_hand:
                t, idx, mid, r, p = self.get_finger_states(left_hand)
                
                # Modified to just require thumb and index to focus on their distance,
                # but making sure it's intentional by keeping other fingers closed.
                if t and idx and not mid and not r and not p:
                    thumb_tip = left_hand[4]
                    index_tip = left_hand[8]
                    dist = self.get_distance(thumb_tip, index_tip)
                    
                    # Map dist (approx 0.02 to 0.18) to volume 0-100%
                    vol_perc = np.clip((dist - 0.02) / 0.16, 0.0, 1.0)
                    
                    if self.volume_interface:
                        target_vol = self.min_vol + (self.max_vol - self.min_vol) * vol_perc
                        self.volume_interface.SetMasterVolumeLevel(target_vol, None)
                        
                    active_mode = "Volume"
                    action_value = vol_perc * 100
                    # Return immediately to avoid other left hand actions if any
                    return active_mode, action_value

            # ---------------------------------------------------------
            # PRIORITY 3: MOUSE CONTROL & CLICKS (Right Hand)
            # Move cursor: Index Pointing OR Pinching
            # Left Click: Thumb to Index Pinch
            # Right Click: Thumb to Middle Pinch
            # ---------------------------------------------------------
            if right_hand:
                t, idx, mid, r, p = self.get_finger_states(right_hand)
                
                thumb_tip = right_hand[4]
                index_tip = right_hand[8]
                middle_tip = right_hand[12]
                wrist = right_hand[0]
                
                dist_left = self.get_distance(thumb_tip, index_tip)
                dist_right = self.get_distance(thumb_tip, middle_tip)
                
                # To avoid false right clicks when middle finger is completely curled
                dist_wrist_mid = self.get_distance(wrist, middle_tip)
                
                is_left_click = dist_left < 0.04
                is_right_click = (dist_right < 0.04) and (dist_wrist_mid > 0.3)
                
                if not hasattr(self, 'mouse_lclick_held'):
                    self.mouse_lclick_held = False
                if not hasattr(self, 'mouse_rclick_held'):
                    self.mouse_rclick_held = False
                
                # Require ring and pinky to be closed to ensure it's a deliberate pointer/pinch gesture
                if not r and not p:
                    # Move if index is open OR we are actively pinching
                    if idx or is_left_click or is_right_click:
                        
                        sensitivity = 2.5
                        x_scaled = (index_tip.x - 0.5) * sensitivity + 0.5
                        y_scaled = (index_tip.y - 0.5) * sensitivity + 0.5
                        
                        raw_pos = np.array([x_scaled, y_scaled])
                        filtered_pos = self.mouse_filter(current_time, raw_pos)
                        
                        screen_x = np.clip(filtered_pos[0] * self.screen_w, 0, self.screen_w)
                        screen_y = np.clip(filtered_pos[1] * self.screen_h, 0, self.screen_h)
                        
                        pyautogui.moveTo(screen_x, screen_y, _pause=False)
                        active_mode = "Mouse"
                        
                        # Left Click Logic (Stateful to prevent spamming)
                        if is_left_click:
                            if not self.mouse_lclick_held:
                                pyautogui.click(button='left', _pause=False)
                                self.mouse_lclick_held = True
                                return "Mouse_LClick", dist_left
                        else:
                            self.mouse_lclick_held = False
                            
                        # Right Click Logic (Stateful to prevent spamming)
                        if is_right_click and not is_left_click:
                            if not self.mouse_rclick_held:
                                pyautogui.click(button='right', _pause=False)
                                self.mouse_rclick_held = True
                                return "Mouse_RClick", dist_right
                        else:
                            self.mouse_rclick_held = False
                            
                        return active_mode, action_value

        except IndexError:
            pass
            
        return active_mode, action_value
        
    def stop(self):
        self.running = False
        self.wait()
