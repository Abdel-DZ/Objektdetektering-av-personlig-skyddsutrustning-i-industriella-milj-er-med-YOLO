# realtime/pipeline.py

# ------------------------------------------------------------
# YOLO INFERENCE PIPELINE
# Runs object detection on incoming frames with FPS tracking and frame counting.
# ------------------------------------------------------------

import time
from ultralytics import YOLO
from deep_sort_realtime.deepsort_tracker import DeepSort

# ------------------------------------------------------------
# SAFETY ENGINE IMPORTS (added, required for alerts)
# ------------------------------------------------------------
from engine.objects import extract_objects_from_yolo, match_objects
from engine.frame_state import build_frame_state
from engine.alerts import evaluate_all_alerts


# Pipeline class
# Loads YOLO model and performs inference on frames

class Pipeline:
    def __init__(self, model_path="models/model5.pt"):
        # Load YOLO model
        self.model = YOLO(model_path)

        # ------------------------------------------------------------
        # DEEPSORT TRACKER — runs in background to stabilize YOLO IDs
        # Corrects ID switches when persons move fast or disappear briefly
        # ------------------------------------------------------------
        self.tracker = DeepSort(max_age=30)

        # ------------------------------------------------------------
        # ID STABILIZATION MAP — maps YOLO IDs to stable DeepSORT IDs
        # Key: YOLO ID, Value: stable DeepSORT track ID
        # ------------------------------------------------------------
        self.id_map = {}

        # Frame tracking
        self.frame_count = 0
        self.fps = 0
        self.last_time = time.time()
        self.fps_update_interval = 1.0  # Update FPS every second

    # Run inference on a single frame
    # Returns raw YOLO results (compatible with extract_objects_from_yolo)
    def run(self, frame):
        # Track inference time for FPS calculation
        start_time = time.time()

        # ------------------------------------------------------------
        # FIX: ENABLE YOLO TRACKING (so box.id is NOT None)
        # ------------------------------------------------------------
        results = self.model.track(frame, persist=True, verbose=False, conf=0.1)

        # ------------------------------------------------------------
        # FORMAT PERSON DETECTIONS FOR DEEPSORT
        # Only send persons to DeepSORT — it stabilizes person IDs only
        # Expected format: ([x1, y1, w, h], confidence, class_id)
        # ------------------------------------------------------------
        detections = []
        yolo_ids = []
        for r in results:
            for box in r.boxes:
                cls_id = int(box.cls[0])
                class_name = self.model.names[cls_id]
                if class_name.lower() != "person":
                    continue
                if box.id is None:
                    continue
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                conf = float(box.conf[0])
                w = x2 - x1
                h = y2 - y1
                try:
                    yolo_id = int(box.id[0])
                except:
                    yolo_id = int(box.id)
                detections.append(([x1, y1, w, h], conf, cls_id))
                yolo_ids.append(yolo_id)

        # ------------------------------------------------------------
        # UPDATE DEEPSORT — get stable track IDs in background
        # ------------------------------------------------------------
        if detections:
            tracks = self.tracker.update_tracks(detections, frame=frame)
            confirmed = [t for t in tracks if t.is_confirmed()]

            # ------------------------------------------------------------
            # BUILD ID MAP — match YOLO ID to stable DeepSORT ID via IoU
            # Stable ID survives even if YOLO assigns new ID next frame
            # ------------------------------------------------------------
            for i, yolo_id in enumerate(yolo_ids):
                if i >= len(detections):
                    break
                dx1 = detections[i][0][0]
                dy1 = detections[i][0][1]
                dx2 = dx1 + detections[i][0][2]
                dy2 = dy1 + detections[i][0][3]

                best_iou = 0.3
                for track in confirmed:
                    tx1, ty1, tx2, ty2 = track.to_ltrb()
                    ix1 = max(dx1, tx1)
                    iy1 = max(dy1, ty1)
                    ix2 = min(dx2, tx2)
                    iy2 = min(dy2, ty2)
                    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
                    area1 = (dx2 - dx1) * (dy2 - dy1)
                    area2 = (tx2 - tx1) * (ty2 - ty1)
                    union = area1 + area2 - inter
                    iou = inter / union if union > 0 else 0
                    if iou > best_iou:
                        best_iou = iou
                        self.id_map[yolo_id] = track.track_id

        # ------------------------------------------------------------
        # SAFETY ENGINE PIPELINE — pass id_map to stabilize person IDs
        # ------------------------------------------------------------
        objects = extract_objects_from_yolo(results, self.model, self.id_map)
        relations = match_objects(objects)

        frame_id = self.frame_count
        frame_state = build_frame_state(objects, relations, frame_id)

        alerts = evaluate_all_alerts(frame_state)

        # Update frame count
        self.frame_count += 1

        # Return raw YOLO results for downstream use
        return results