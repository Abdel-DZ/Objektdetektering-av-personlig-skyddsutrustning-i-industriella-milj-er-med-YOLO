# realtime/visualize.py

# ------------------------------------------------------------
# VISUALIZATION MODULE
# Draws bounding boxes and labels on frames.
# ------------------------------------------------------------

import cv2

# Visualizer class
# Renders detection results on video frames

class Visualizer:
    def __init__(self, class_names):
        # Store class names for label rendering
        self.class_names = class_names

    # Draw bounding boxes and class labels on a frame
    # Returns the annotated frame
    def draw(self, frame, detections):
        for det in detections:
            x1, y1, x2, y2 = map(int, det["bbox"])
            cls = det["class_id"]
            conf = det["confidence"]

            label = f"{self.class_names[cls]} {conf:.2f}"

            # Draw rectangle
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0,255,0), 2)

            # Draw label text
            cv2.putText(
                frame,
                label,
                (x1, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0,255,0),
                2
            )

        return frame
