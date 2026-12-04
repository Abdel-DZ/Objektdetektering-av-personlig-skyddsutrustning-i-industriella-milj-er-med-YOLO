# realtime/sahi.py

# ------------------------------------------------------------
# SLICED INFERENCE (SAHI-STYLE)
# Small objects (people far from the camera) are often missed because
# they shrink to a few pixels at 640. Here the frame is also cut into
# a grid of overlapping tiles; each tile is run at full model size, so
# small objects appear larger. Tile detections that the normal
# full-frame pass already found are dropped; the rest are ADDED to it.
#
# Measured on the model5 test set (scripts/eval_model5.py):
#   plain, conf 0.3 : 19 % missed, 2037 false alarms
#   SAHI,  conf 0.4 : 16 % missed, 2235 false alarms
# Cost: about (grid*grid + 1) model runs per frame -> needs a GPU / Jetson
# for live video. Enable with DETECTION.sahi.enabled in settings.json.
# ------------------------------------------------------------

import numpy as np


def tile_grid(w, h, grid=2, overlap=0.2):
    """Pixel tiles (x1, y1, x2, y2) covering a w x h frame with overlap."""
    tw = w / (grid - (grid - 1) * overlap)
    th = h / (grid - (grid - 1) * overlap)
    tiles = []
    for gy in range(grid):
        for gx in range(grid):
            x1, y1 = int(gx * tw * (1 - overlap)), int(gy * th * (1 - overlap))
            x2 = w if gx == grid - 1 else min(int(x1 + tw), w)  # last tile reaches the edge
            y2 = h if gy == grid - 1 else min(int(y1 + th), h)
            tiles.append((x1, y1, x2, y2))
    return tiles


def is_cut(box, tile, w, h, eps=2.0):
    """True if a tile box touches an INNER tile edge (object cut in half)."""
    bx1, by1, bx2, by2 = box
    tx1, ty1, tx2, ty2 = tile
    return ((tx1 > 0 and bx1 <= tx1 + eps) or (ty1 > 0 and by1 <= ty1 + eps) or
            (tx2 < w and bx2 >= tx2 - eps) or (ty2 < h and by2 >= ty2 - eps))


def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def extra_detections(base, tile_dets, iou_thr=0.5):
    """
    base, tile_dets: lists of (cls, conf, (x1, y1, x2, y2)).
    Returns tile detections not already in `base`, with duplicates
    between overlapping tiles removed (per-class greedy NMS).
    """
    kept = []
    for d in sorted(tile_dets, key=lambda d: -d[1]):
        if any(k[0] == d[0] and iou(k[2], d[2]) >= iou_thr for k in base + kept):
            continue
        kept.append(d)
    return kept


def predict_tiles(model, frame, conf, grid=2, overlap=0.2, imgsz=640, device=None):
    """Run the model on every tile; boxes are returned in frame pixels."""
    h, w = frame.shape[:2]
    tiles = tile_grid(w, h, grid, overlap)
    crops = [frame[y1:y2, x1:x2] for x1, y1, x2, y2 in tiles]
    dets = []
    for r, tile in zip(model.predict(crops, conf=conf, imgsz=imgsz, device=device, verbose=False), tiles):
        tx1, ty1 = tile[0], tile[1]
        for c, s, b in zip(r.boxes.cls.tolist(), r.boxes.conf.tolist(), r.boxes.xyxy.tolist()):
            box = (b[0] + tx1, b[1] + ty1, b[2] + tx1, b[3] + ty1)
            if not is_cut(box, tile, w, h):
                dets.append((int(c), float(s), box))
    return dets


# ------------------------------------------------------------
# Result objects that look like Ultralytics results to the rest of
# the backend (extract_objects_from_yolo, results[0].plot()).
# ------------------------------------------------------------

class ExtraBox:
    def __init__(self, cls, conf, xyxy, track_id=None):
        self.cls = np.array([cls])
        self.conf = np.array([conf])
        self.xyxy = np.array([list(xyxy)], dtype=float)
        self.id = None if track_id is None else np.array([track_id])


class MergedResult:
    """Full-frame YOLO result plus extra boxes found in the tiles."""

    def __init__(self, base, extras, names):
        self.base = base
        self.names = names
        self.extras = extras
        self.boxes = list(base.boxes) if base.boxes is not None else []
        self.boxes += extras

    def plot(self):
        import cv2
        img = self.base.plot()
        for b in self.extras:
            x1, y1, x2, y2 = map(int, b.xyxy[0])
            label = f"{self.names[int(b.cls[0])]} {float(b.conf[0]):.2f}"
            cv2.rectangle(img, (x1, y1), (x2, y2), (0, 165, 255), 2)
            cv2.putText(img, label, (x1, max(y1 - 4, 10)), cv2.FONT_HERSHEY_SIMPLEX,
                        0.5, (0, 165, 255), 1)
        return img
