# realtime/pipeline.py

# ------------------------------------------------------------
# YOLO INFERENCE PIPELINE
# Runs object detection on incoming frames with FPS tracking and frame counting.
# ------------------------------------------------------------

import time
from ultralytics import YOLO
from deep_sort_realtime.deepsort_tracker import DeepSort

from engine.settings import get_detection_settings
from realtime.device import resolve_device
from realtime.reid import PersonGallery, appearance_feature
from realtime.sahi import ExtraBox, MergedResult, extra_detections, predict_tiles

# Person crops smaller than this (pixels high) are too blurry to describe
MIN_REID_HEIGHT = 40

# Extra (tile-only) persons get YOLO-style ids above this offset; they are
# then mapped to stable DeepSORT ids through id_map like any other person.
EXTRA_ID_OFFSET = 1_000_000


# Pipeline class
# Loads YOLO model and performs inference on frames

class Pipeline:
    def __init__(self, model_path=None, confidence=None, det=None):
        det = det or get_detection_settings()
        # GPU / CPU (realtime/device.py starts CUDA before YOLO touches it)
        self.device_setting = det.get("device")
        self.device, self.device_label = resolve_device(self.device_setting)
        self.fixed_confidence = confidence

        # Load YOLO model
        self.model_path = model_path or det["model_path"]
        self.model = YOLO(self.model_path)
        self.tile_model = None

        # ------------------------------------------------------------
        # DEEPSORT TRACKER — runs in background to stabilize YOLO IDs
        # Corrects ID switches when persons move fast or disappear briefly
        # ------------------------------------------------------------
        # Its appearance model runs on the same device as YOLO
        self.tracker = self._new_tracker()

        # ------------------------------------------------------------
        # ID STABILIZATION MAP — maps YOLO IDs to stable DeepSORT IDs
        # Key: YOLO ID, Value: stable DeepSORT track ID
        # ------------------------------------------------------------
        self.id_map = {}

        # ------------------------------------------------------------
        # RE-IDENTIFICATION — DeepSORT ids end when a person leaves the
        # view; the gallery gives a returning person their id from earlier
        # today. id_map values are these day person ids (1, 2, 3 ...).
        # ------------------------------------------------------------
        self.reid_gallery = PersonGallery()
        self.gallery = None

        self.apply_settings(det)

        # Frame tracking
        self.frame_count = 0
        self.fps = 0
        self.last_time = time.time()
        self.fps_update_interval = 1.0  # Update FPS every second

    def _new_tracker(self):
        return DeepSort(max_age=30, embedder_gpu=self.device != "cpu")

    def apply_settings(self, det=None):
        """(Re)apply device / SAHI / re-ID settings, e.g. after a change in
        the UI. Today's re-ID memory is kept when settings change."""
        det = det or get_detection_settings()

        # GPU <-> CPU: the tracker's appearance model must move as well
        if hasattr(self, "tracker") and det.get("device") != self.device_setting:
            self.device_setting = det.get("device")
            device, self.device_label = resolve_device(self.device_setting)
            if device != self.device:
                self.device = device
                self.tracker = self._new_tracker()
                self.id_map = {}
        self.sahi = det["sahi"]
        if self.fixed_confidence is not None:
            self.confidence = self.fixed_confidence
        elif self.sahi.get("enabled"):
            # SAHI adds detections, so it runs with a stricter threshold
            self.confidence = self.sahi.get("confidence", det["confidence"])
        else:
            self.confidence = det["confidence"]

        # Tiles need their own model instance: calling predict() on the
        # tracking model would feed tile boxes into its tracker.
        if self.sahi.get("enabled") and self.tile_model is None:
            self.tile_model = YOLO(self.model_path)
        elif not self.sahi.get("enabled"):
            self.tile_model = None

        reid = det.get("reid", {})
        self.reid_gallery.match_threshold = float(reid.get("match_threshold", 0.95))
        self.reid_gallery.min_gap_seconds = float(reid.get("min_gap_seconds", 0.5))
        self.gallery = self.reid_gallery if reid.get("enabled", True) else None

    # Run inference on a single frame
    # Returns raw YOLO results (compatible with extract_objects_from_yolo)
    def run(self, frame, now=None):
        # `now`: frame time in seconds (video files pass their own clock)
        start_time = time.time()
        now = start_time if now is None else now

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
            matched = []     # (yolo_id, track, box)
            for i, yolo_id in enumerate(yolo_ids):
                if i >= len(detections):
                    break
                dx1 = detections[i][0][0]
                dy1 = detections[i][0][1]
                dx2 = dx1 + detections[i][0][2]
                dy2 = dy1 + detections[i][0][3]

                best_iou, best_track = 0.3, None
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
                        best_iou, best_track = iou, track
                if best_track is None:
                    continue
                matched.append((yolo_id, best_track, (dx1, dy1, dx2, dy2)))

            if self.gallery is None:
                for yolo_id, track, _ in matched:
                    # DeepSORT gives ids as text ("12"); persons are numbers everywhere
                    try:
                        self.id_map[yolo_id] = int(track.track_id)
                    except (TypeError, ValueError):
                        self.id_map[yolo_id] = track.track_id
            else:
                # Known tracks first, then new ones: a new track may take
                # over a person id only if no other box in this picture has it
                matched.sort(key=lambda m: not self.gallery.known(m[1].track_id))
                taken = set()
                for yolo_id, track, box in matched:
                    feat = self._feature(frame, *box)
                    pid = self.gallery.assign(track.track_id, feat, now, box=box, taken=taken)
                    taken.add(pid)
                    self.id_map[yolo_id] = pid

        # NOTE: the safety engine is run by the caller (engine.engine),
        # so it is not evaluated twice per frame.

        # Update frame count
        self.frame_count += 1

        # Return raw YOLO results for downstream use
        return results

    @staticmethod
    def _feature(frame, x1, y1, x2, y2):
        """Appearance of one person box, or None if too small to trust."""
        h, w = frame.shape[:2]
        x1, y1 = max(0, int(x1)), max(0, int(y1))
        x2, y2 = min(w, int(x2)), min(h, int(y2))
        if y2 - y1 < MIN_REID_HEIGHT or x2 - x1 < 4:
            return None
        return appearance_feature(frame[y1:y2, x1:x2])