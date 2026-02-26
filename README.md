# 🖐️ GestureFlow AI 

Welcome to **GestureFlow AI**, a next-generation desktop utility that allows you to seamlessly control your Windows system entirely hands-free using precise, AI-powered hand tracking. Built with **Python, MediaPipe, OpenCV, and PyQt6**, it creates an invisible, split-hand operating environment right from your webcam.

---

## 🚀 Features

GestureFlow completely redesigns gesture-based interaction by utilizing a split-hand architecture. By isolating specific system actions to specific hands, it entirely eliminates "accidental" or overlapping gestures.

### 🖱️ Right Hand: Precision Cursor & Clicking
Your right hand is your invisible mouse.
* **Movement:** Simply raise your right hand and extend your **Index Finger**. The cursor dynamically follows the tip of your finger with high-precision smoothing.
* **Left Click:** Pinch your **Thumb and Index Finger** together.
* **Right Click:** Pinch your **Thumb and Middle Finger** together.
* *Note:* Clicks are stateful and debounce-protected, eliminating double-clicking or "spam" clicking issues.

### 🔊 Left Hand: Dynamic Volume Control
Your left hand is your physical slider.
* **Volume Control:** Extend your **Thumb and Index Finger** (in an "L" shape) and bring them into frame.
* Simply **stretch or pinch** the distance between these two fingers to seamlessly map your system's master volume from 0% (pinched) to 100% (stretched).

### 📸 Both Hands: Global System Shortcuts
* **Instant Screenshot:** Bring both hands into the frame and hold up the **Peace Sign** (Index + Middle fingers extended) simultaneously. Alternatively, hold up **Two Closed Fists**. An instant screenshot of your desktop will be captured.

### 💅 Beautiful Interactivity
The application doesn't just run in a terminal; it features a stunning, frameless **Glassmorphism UI** built with PyQt6. You get real-time, glowing neon skeletal feedback of your hands overlaid dynamically on the screen, letting you know exactly what the AI sees without obstructing your work!

---

## 🛠️ Tech Stack
* **Python 3.10+**
* **Google MediaPipe** - For lightning-fast, high-confidence skeletal hand tracking.
* **OpenCV (cv2)** - For webcam feed processing and drawing the neon skeleton canvas.
* **PyQt6** - For rendering the transparent, glassmorphic desktop overlay.
* **PyAutoGUI** - For cross-origin mouse control and screenshot capture.
* **Pycaw** - For direct interaction with the Windows Core Audio API for volume control.

---

## ⚙️ Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/GestureFlowAI.git
cd GestureFlowAI
```

### 2. Install Dependencies
It is highly recommended to use a virtual environment.
```bash
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### 3. Download the MediaPipe Model
Ensure you have the `hand_landmarker.task` file downloaded and placed in the root of the project directory. The program relies on this file to map hand coordinates.

### 4. Run the Application
```bash
python main.py
```
A sleek UI overlay will launch, and your webcam LED will turn on. Raise your hands and take control!

---

## 🧠 Under the Hood

* **One-Euro Filter:** The application implements the 1€ filter for mouse cursor smoothing. High-frequency noise (jitter) is eliminated when moving slowly, while lag is minimized during fast hand movements.
* **Asynchronous Threading:** To prevent the heavy AI-tracking loop from freezing the graphical interface, the core camera/gesture engine is decoupled using PyQt `QThread`.

## 📌 Future Refinements & Roadmap
* Fine-tuning of mouse acceleration curves.
* Addition of a scrolling gesture (e.g., all 5 fingers open).
* Multi-monitor support and absolute/relative unified mapping.
* Customizable configurations to edit gesture-action pairings.

---

*Made with ❤️ for a hands-free future.*
