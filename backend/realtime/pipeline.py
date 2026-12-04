# realtime/pipeline.py

# ------------------------------------------------------------
# YOLO INFERENCE PIPELINE
# Runs object detection on incoming frames with FPS tracking and frame counting.
# ------------------------------------------------------------

import time
from ultralytics import YOLO
from deep_sort_realtime.deepsort_tracker import DeepSort

from engine.settings import get_detection_settings
from realtime.sahi import ExtraBox, MergedResult, extra_detections, predict_tiles

# Extra (tile-only) persons get YOLO-style ids above this offset; they are
# then mapped to stable DeepSORT ids through id_map like any other person.
EXTRA_ID_OFFSET = 1_000_000


# Pipeline class
# Loads YOLO model and performs inference on frames

class Pipeline:
    def __init__(self, model_path=None, confidence=None):
        det = get_detection_settings()
        self.sahi = det["sahi"]
        self.device = det.get("device")
        if confidence is not None:
            self.confidence = confidence
        elif self.sahi.get("enabled"):
            # SAHI adds detections, so it runs with a stricter threshold
            self.confidence = self.sahi.get("confidence", det["confidence"])
        else:
            self.confidence = det["confidence"]

        # Load YOLO model
        self.model_path = model_path or det["model_path"]
        self.model = YOLO(self.model_path)
        # Tiles need their own model instance: calling predict() on the
        # tracking model would feed tile boxes into its tracker.
        self.tile_model = YOLO(self.model_path) if self.sahi.get("enabled") else None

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
        results = self.model.track(frame, persist=True, verbose=False, conf=self.confidence,
                                   device=self.device)

        # ------------------------------------------------------------
        # SAHI — add objects that only the tiles found (small / far away)
        # ------------------------------------------------------------
        extras = []
        if self.tile_model is not None and results:
            base = [(int(b.cls[0]), float(b.conf[0]), tuple(b.xyxy[0].tolist()))
                    for b in results[0].boxes]
            tile_dets = predict_tiles(self.tile_model, frame, self.confidence,
                                      grid=int(self.sahi.get("grid", 2)),
                                      overlap=float(self.sahi.get("overlap", 0.2)),
                                      device=self.device)
            extras = [ExtraBox(c, s, xyxy) for c, s, xyxy in extra_detections(base, tile_dets)]
            for i, b in enumerate(extras):
                if self.model.names[int(b.cls[0])].lower() == "person":
                    b.id = [EXTRA_ID_OFFSET + i]  # per-frame id, mapped below
            results = [MergedResult(results[0], extras, self.model.names)]

        # ------------------------------------------------------------
        # FORMAT PERSON DETECTIONS FOR DEEPSORT
        # Only send persons to DeepSORT — it stabilizes person IDs only
        # Expected format: ([x1, y1, w, h], confidence, class_id)
        # ------------------------------------------------------------
        detections = []
        yolo_ids = []
        # Per-frame ids of tile-only persons are re-mapped every frame
        for k in [k for k in self.id_map if k >= EXTRA_ID_OFFSET]:
            del self.id_map[k]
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

        # NOTE: the safety engine is run by the caller (engine.engine),
        # so it is not evaluated twice per frame.

        # Update frame count
        self.frame_count += 1

        # Return raw YOLO results for downstream use
        return results