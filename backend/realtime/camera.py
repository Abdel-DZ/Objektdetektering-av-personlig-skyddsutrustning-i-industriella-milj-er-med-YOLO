# realtime/camera.py

# ------------------------------------------------------------
# CAMERA MODULE
# Handles video capture from USB camera, IP streams or video files.
# ------------------------------------------------------------

import cv2

# Camera class
# Opens a video source and provides frame-by-frame access

class Camera:
    def __init__(self, source=0):
        # Initialize camera or video file
        self.source = source
        self.cap = cv2.VideoCapture(source)

    # Read a single fram from the camera
    # Returns None if frame cannot be read
    def read(self):
        if not self.cap.isOpened():
            return None
        
        ret, frame = self.cap.read()
        if not ret:
            return None
        
        return frame
    
    # Release camera resources
    def release(self):
        if self.cap:
            self.cap.release()

