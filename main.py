import sys
from PyQt6.QtWidgets import QApplication
from ui_overlay import GlassOverlay
from gesture_engine import CameraWorker

def main():
    app = QApplication(sys.argv)
    
    # Initialize the beautiful UI
    overlay = GlassOverlay()
    
    # Initialize the worker thread
    worker = CameraWorker()
    
    # Connect signals
    worker.frame_ready.connect(overlay.update_state)
    
    # Show UI and Start processing
    overlay.show()
    worker.start()
    
    # Ensure graceful exit
    app.aboutToQuit.connect(worker.stop)
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
