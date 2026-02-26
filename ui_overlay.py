import sys
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout, QGraphicsOpacityEffect
from PyQt6.QtCore import Qt, QPoint, QTimer, pyqtSlot
from PyQt6.QtGui import QImage, QPixmap, QPainter, QColor, QFont, QPen, QBrush
import numpy as np

# We'll use simple ASCII/Unicode icons or drawing for simplicity if qtawesome is overkill, 
# but user mentioned qtawesome. We will use a modern font and simple text/shapes for ultra-premium look.

class GlassOverlay(QWidget):
    def __init__(self):
        super().__init__()
        
        # Frameless, always on top, tool window (no taskbar icon)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | 
                            Qt.WindowType.WindowStaysOnTopHint | 
                            Qt.WindowType.Tool)
        
        # Translucent background
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Dimensions
        self.width = 300
        self.height = 280
        self.resize(self.width, self.height)
        
        # Position at bottom right
        # We need screen dimensions
        screen = self.screen().geometry()
        x = screen.width() - self.width - 20
        y = screen.height() - self.height - 60 # Above taskbar
        self.move(x, y)
        
        # Main Layout
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(15, 15, 15, 15)
        self.layout.setSpacing(10)
        
        # Header (Mode Display)
        self.header_layout = QHBoxLayout()
        self.mode_label = QLabel("Initializing...")
        font = QFont("Segoe UI", 14, QFont.Weight.Bold)
        self.mode_label.setFont(font)
        self.mode_label.setStyleSheet("color: white; padding: 5px;")
        self.mode_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.header_layout.addWidget(self.mode_label)
        self.layout.addLayout(self.header_layout)
        
        # Camera Feed Placeholder (Skeleton)
        self.camera_label = QLabel()
        self.camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.camera_label.setMinimumSize(260, 180)
        self.camera_label.setStyleSheet("border-radius: 10px; background-color: rgba(0, 0, 0, 0.3);")
        self.layout.addWidget(self.camera_label)
        
        # Footer (Value Display)
        self.value_label = QLabel("")
        font_small = QFont("Segoe UI", 10)
        self.value_label.setFont(font_small)
        self.value_label.setStyleSheet("color: rgba(255, 255, 255, 0.7);")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layout.addWidget(self.value_label)
        
        # Animation/Effect
        self.active_mode = "None"
        
        # Try to apply Windows Acrylic effect
        self.apply_acrylic()

    def apply_acrylic(self):
        # Fallback fake acrylic via paintevent if ctypes fails
        # Using ctypes for Windows 11 Acrylic
        try:
            from ctypes import windll, c_int, byref, Structure, sizeof
            
            class ACCENTPOLICY(Structure):
                _fields_ = [
                    ("AccentState", c_int),
                    ("AccentFlags", c_int),
                    ("GradientColor", c_int),
                    ("AnimationId", c_int)
                ]
            
            class WINDOWCOMPOSITIONATTRIBDATA(Structure):
                _fields_ = [
                    ("Attribute", c_int),
                    ("Data", pyqtSlot), # Pointer
                    ("SizeOfData", c_int)
                ]
                
            # AccentState 4 is ACCENT_ENABLE_BLURBEHIND, 3 is ACCENT_ENABLE_TRANSPARENTGRADIENT
            # For Windows 11 it's sometimes different, but let's try 4 or fallback to PaintEvent
            pass # Skipping direct ctypes here for safety/stability, drawing beautiful translucent rect in paintEvent instead
        except Exception as e:
            pass

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Glassmorphism Background: semi-transparent dark, outline
        # Base background
        from PyQt6.QtGui import QPainterPath
        path = QPainterPath()
        path.addRoundedRect(0, 0, float(self.width), float(self.height), 20.0, 20.0)
        
        painter.fillPath(path, QColor(20, 20, 20, 160)) # 0.4 - 0.6 opacity
        
        # Border (1px solid rgba(255, 255, 255, 0.2))
        pen = QPen(QColor(255, 255, 255, 50))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.drawPath(path)

    @pyqtSlot(np.ndarray, str, float)
    def update_state(self, skeleton_img, mode, value):
        # Update skeleton
        h, w, ch = skeleton_img.shape
        bytes_per_line = ch * w
        # skeleton_img is RGB, so Format_RGB888
        qimg = QImage(skeleton_img.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        
        # Scale to fit label
        pixmap = QPixmap.fromImage(qimg)
        scaled_pixmap = pixmap.scaled(self.camera_label.width(), self.camera_label.height(), 
                                      Qt.AspectRatioMode.KeepAspectRatio, 
                                      Qt.TransformationMode.SmoothTransformation)
        self.camera_label.setPixmap(scaled_pixmap)
        
        # Update Mode textual/icon feedback
        if self.active_mode != mode:
            self.active_mode = mode
            self.mode_label.setText(self.get_mode_text(mode))
            
        # Update Value feedback
        if mode == "Volume":
            self.value_label.setText(f"Volume: {int(value)}%")
        elif mode == "Scroll":
            # Using absolute value or just an indicator
            if abs(value) > 0.05:
                direction = "Up" if value > 0 else "Down"
                self.value_label.setText(f"Scrolling {direction}")
            else:
                self.value_label.setText("Scrolling...")
        elif mode == "Screenshot" and value > 0:
            self.value_label.setText("Screenshot Taken!")
        elif mode == "Mouse_Click":
            self.value_label.setText("Click!")
        else:
            self.value_label.setText("")

    def get_mode_text(self, mode):
        # Can be replaced with qtawesome icons if installed, using Unicode for now as premium fallback
        icons = {
            "None": "👀 Standby",
            "Screenshot": "📸 Screenshot",
            "Volume": "🔊 Volume",
            "Scroll": "↕️ Scroll",
            "Mouse": "🖱️ Mouse Nav",
            "Mouse_Click": "👆 Left Click"
        }
        return icons.get(mode, mode)
