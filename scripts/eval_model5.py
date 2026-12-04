# scripts/eval_model5.py

# ------------------------------------------------------------
# HOW MUCH DOES THE MODEL MISS?
#
# Part 1 - labeled test images (exact numbers)
#   Runs the model once on the test split, matches every prediction
#   to the ground-truth boxes (IoU >= 0.5, same class) and counts
#   hits, misses and false alarms per class at several confidence
#   thresholds. Misses are also split by object size, because small
#   (far away) objects are where detectors usually fail.
#
# Part 2 - videos (no labels, so stability instead of exact misses)
#   Tracks people through each video and measures how often a tracked
#   person "disappears" for a frame while still being in the scene
#   (drop rate), and how often a helmet / vest is found on them.
#
# Usage (from scripts/):
#   python eval_model5.py --data-root "D:/.../data/processed5" --videos "D:/.../data/videos"
#   python eval_model5.py --data-root ... --skip-videos
# Results: results/eval_model5/report.md (+ csv files)
# ------------------------------------------------------------

import argparse
import csv
import json
import glob
import os
from collections import defaultdict

# Load GPU kernels on demand: eager loading cost ~2.5 GB RAM and crashed
# on a 7 GB laptop (see backend/realtime/device.py)
os.environ.setdefault("CUDA_MODULE_LOADING", "LAZY")

import numpy as np
from ultralytics import YOLO

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DEFAULT_WEIGHTS = os.path.join(ROOT, "backend", "models", "model5.pt")
OUT_DIR = os.path.join(ROOT, "results", "eval_model5")
IMGSZ = 640
SAHI = False

THRESHOLDS = [0.1, 0.2, 0.3, 0.4, 0.5]
IOU_MATCH = 0.5
# Object size by box area relative to the image (COCO-like split)
SIZE_BUCKETS = [("liten", 0.0, 0.005), ("mellan", 0.005, 0.05), ("stor", 0.05, 1.01)]
PPE_FOR_PERSON = ["helmet", "safety_vest"]


# ------------------------------------------------------------
# PART 1 - TEST IMAGES
# ------------------------------------------------------------

def read_labels(path):
    """YOLO txt -> list of (cls, cx, cy, w, h) normalized."""
    if not os.path.isfile(path):
        return []
    rows = []
    with open(path) as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 5:
                rows.append((int(float(parts[0])), *map(float, parts[1:5])))
    return rows


def xywhn_to_xyxyn(cx, cy, w, h):
    return np.array([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2])


def iou_matrix(a, b):
    """a: (N,4), b: (M,4) xyxy -> (N,M) IoU."""
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    x1 = np.maximum(a[:, None, 0], b[None, :, 0])
    y1 = np.maximum(a[:, None, 1], b[None, :, 1])
    x2 = np.minimum(a[:, None, 2], b[None, :, 2])
    y2 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    area_a = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    area_b = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    return inter / (area_a[:, None] + area_b[None, :] - inter + 1e-9)


def size_bucket(area):
    for name, lo, hi in SIZE_BUCKETS:
        if lo <= area < hi:
            return name
    return SIZE_BUCKETS[-1][0]


def match_image(gt, preds, conf):
    """
    Greedy match (highest confidence first) per class.
    gt: list of (cls, box_xyxyn); preds: list of (cls, conf, box_xyxyn)
    Returns (tp_per_cls, fn list of (cls, area), fp_per_cls)
    """
    tp, fp = defaultdict(int), defaultdict(int)
    missed = []
    classes = {g[0] for g in gt} | {p[0] for p in preds}
    for c in classes:
        g_boxes = np.array([g[1] for g in gt if g[0] == c]).reshape(-1, 4)
        p_list = sorted([p for p in preds if p[0] == c and p[1] >= conf], key=lambda p: -p[1])
        p_boxes = np.array([p[2] for p in p_list]).reshape(-1, 4)
        ious = iou_matrix(p_boxes, g_boxes)
        used = set()
        for i in range(len(p_boxes)):
            best_j, best_iou = -1, IOU_MATCH
            for j in range(len(g_boxes)):
                if j not in used and ious[i, j] >= best_iou:
                    best_j, best_iou = j, ious[i, j]
            if best_j >= 0:
                used.add(best_j)
                tp[c] += 1
            else:
                fp[c] += 1
        for j in range(len(g_boxes)):
            if j not in used:
                b = g_boxes[j]
                missed.append((c, float((b[2] - b[0]) * (b[3] - b[1]))))
    return tp, missed, fp


def r_to_preds(r, x0=0.0, y0=0.0, sx=1.0, sy=1.0):
    """YOLO result -> [[cls, conf, x1n, y1n, x2n, y2n], ...] in full-image coords."""
    out = []
    for c, s, b in zip(r.boxes.cls.cpu().numpy(), r.boxes.conf.cpu().numpy(),
                       r.boxes.xyxyn.cpu().numpy()):
        out.append([int(c), float(s), float(x0 + b[0] * sx), float(y0 + b[1] * sy),
                    float(x0 + b[2] * sx), float(y0 + b[3] * sy)])
    return out


def predict_sliced(model, path, conf, imgsz, device, grid=2, overlap=0.2, merge_iou=0.5):
    """
    SAHI-style inference: the whole image plus a grid x grid set of
    overlapping tiles, each run at imgsz. Small objects become larger
    inside a tile. Results are mapped back and merged with per-class NMS.
    """
    import cv2

    img = cv2.imread(path)
    h, w = img.shape[:2]
    tw, th = w / (grid - (grid - 1) * overlap), h / (grid - (grid - 1) * overlap)
    step_x, step_y = tw * (1 - overlap), th * (1 - overlap)

    crops, offsets = [img], [(0.0, 0.0, 1.0, 1.0)]
    for gy in range(grid):
        for gx in range(grid):
            x1, y1 = int(gx * step_x), int(gy * step_y)
            x2, y2 = min(int(x1 + tw), w), min(int(y1 + th), h)
            crops.append(img[y1:y2, x1:x2])
            offsets.append((x1 / w, y1 / h, (x2 - x1) / w, (y2 - y1) / h))

    preds = []
    results = model.predict(crops, conf=conf, imgsz=imgsz, device=device, verbose=False)
    for i, (r, (x0, y0, sx, sy)) in enumerate(zip(results, offsets)):
        for p in r_to_preds(r, x0, y0, sx, sy):
            # A tile box touching an INNER tile edge is a cut-off object:
            # drop it, the whole image / neighbouring tile sees it whole.
            if i > 0:
                e = 0.003
                cut = ((x0 > 0 and p[2] <= x0 + e) or (y0 > 0 and p[3] <= y0 + e) or
                       (x0 + sx < 1 and p[4] >= x0 + sx - e) or (y0 + sy < 1 and p[5] >= y0 + sy - e))
                if cut:
                    continue
            preds.append(p)
    if not preds:
        return []
    import torch
    from torchvision.ops import batched_nms
    t = torch.tensor(preds)
    keep = batched_nms(t[:, 2:6], t[:, 1], t[:, 0].long(), merge_iou)
    return [preds[j] for j in keep.tolist()]


def merge_ios(preds, thr=0.5):
    """
    Per-class greedy merge like SAHI: overlap is measured as
    intersection / smaller box (IoS), so a half-person cut by a tile edge
    is merged into the whole person instead of becoming a false alarm.
    The kept box is grown to cover the merged one.
    """
    kept = []
    for p in sorted(preds, key=lambda p: -p[1]):
        for k in kept:
            if k[0] != p[0]:
                continue
            ix = max(0.0, min(k[4], p[4]) - max(k[2], p[2]))
            iy = max(0.0, min(k[5], p[5]) - max(k[3], p[3]))
            inter = ix * iy
            smaller = min((k[4] - k[2]) * (k[5] - k[3]), (p[4] - p[2]) * (p[5] - p[3]))
            if smaller > 0 and inter / smaller >= thr:
                k[2], k[3] = min(k[2], p[2]), min(k[3], p[3])
                k[4], k[5] = max(k[4], p[4]), max(k[5], p[5])
                break
        else:
            kept.append(list(p))
    return kept


def eval_images(model, data_root, imgsz, device, batch, limit=None, sahi=False):
    img_dir = os.path.join(data_root, "images", "test")
    lbl_dir = os.path.join(data_root, "labels", "test")
    images = sorted(
        p for ext in ("jpg", "jpeg", "png", "bmp", "webp")
        for p in glob.glob(os.path.join(img_dir, f"*.{ext}"))
    )
    if not images:
        raise SystemExit(f"No test images in {img_dir}")
    if limit:
        images = images[:limit]
    print(f"[1/2] {len(images)} test images, predicting once at conf={min(THRESHOLDS)} ...")

    names = model.names

    # Resume: predictions are appended to a cache file after every batch,
    # so a crashed run continues where it stopped instead of starting over.
    cache_path = os.path.join(OUT_DIR, "predictions_cache.jsonl")
    cache = {}
    if os.path.isfile(cache_path):
        with open(cache_path, encoding="utf-8") as f:
            for line in f:
                try:
                    row = json.loads(line)
                    cache[row["img"]] = row["preds"]
                except (ValueError, KeyError):
                    continue  # half-written line after a crash: redo that image
        print(f"  resuming: {len(cache)} images already done")

    todo = [p for p in images if os.path.basename(p) not in cache]
    with open(cache_path, "a", encoding="utf-8") as cache_f:
        for start in range(0, len(todo), batch):
            chunk = todo[start:start + batch]
            if sahi:
                all_preds = [predict_sliced(model, p, min(THRESHOLDS), imgsz, device) for p in chunk]
            else:
                all_preds = [r_to_preds(r) for r in model.predict(
                    chunk, conf=min(THRESHOLDS), imgsz=imgsz, device=device, verbose=False)]
            for path, preds in zip(chunk, all_preds):
                cache[os.path.basename(path)] = preds
                cache_f.write(json.dumps({"img": os.path.basename(path), "preds": preds}) + "\n")
            cache_f.flush()
            print(f"  {len(images) - len(todo) + min(start + batch, len(todo))}/{len(images)}",
                  end="\r", flush=True)

    gt_all, pred_all = [], []
    for path in images:
        stem = os.path.splitext(os.path.basename(path))[0]
        gt_all.append([(c, xywhn_to_xyxyn(*xywh))
                       for c, *xywh in read_labels(os.path.join(lbl_dir, stem + ".txt"))])
        pred_all.append([(int(p[0]), float(p[1]), np.array(p[2:6]))
                         for p in cache[os.path.basename(path)]])
    print()

    gt_count = defaultdict(int)
    gt_size_count = defaultdict(int)
    for gt in gt_all:
        for c, b in gt:
            gt_count[c] += 1
            gt_size_count[(c, size_bucket(float((b[2] - b[0]) * (b[3] - b[1]))))] += 1

    per_conf = {}
    for conf in THRESHOLDS:
        tp, fp = defaultdict(int), defaultdict(int)
        missed_size = defaultdict(int)
        for gt, preds in zip(gt_all, pred_all):
            t, m, f = match_image(gt, preds, conf)
            for c, v in t.items():
                tp[c] += v
            for c, v in f.items():
                fp[c] += v
            for c, area in m:
                missed_size[(c, size_bucket(area))] += 1
        per_conf[conf] = (tp, fp, missed_size)

    return names, gt_count, gt_size_count, per_conf, len(images)


# ------------------------------------------------------------
# PART 2 - VIDEOS
# ------------------------------------------------------------

def center_inside(box, person):
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    return person[0] <= cx <= person[2] and person[1] <= cy <= person[3]


def eval_video(model, path, conf, imgsz, device, save_video, max_frames=None):
    names = model.names
    person_cls = [k for k, v in names.items() if v == "person"]
    ppe_cls = {k: v for k, v in names.items() if v in PPE_FOR_PERSON}

    track_frames = defaultdict(list)          # track id -> frame indices seen
    ppe_hits = defaultdict(int)               # ppe name -> person-frames with it
    person_frames = 0
    frames = 0
    writer = None

    stream = model.track(path, conf=conf, imgsz=imgsz, device=device, stream=True,
                         persist=True, verbose=False, tracker="bytetrack.yaml")
    for fi, r in enumerate(stream):
        if max_frames and fi >= max_frames:
            break
        frames += 1
        if fi % 100 == 0:
            print(f"  frame {fi}", end="\r")
        boxes = r.boxes
        cls = boxes.cls.cpu().numpy().astype(int) if len(boxes) else np.array([])
        xyxy = boxes.xyxy.cpu().numpy() if len(boxes) else np.zeros((0, 4))
        ids = boxes.id.cpu().numpy().astype(int) if boxes.id is not None else None

        persons = [(i, xyxy[i]) for i in range(len(cls)) if cls[i] in person_cls]
        for i, pbox in persons:
            person_frames += 1
            if ids is not None:
                track_frames[ids[i]].append(fi)
            for c_id, c_name in ppe_cls.items():
                if any(cls[j] == c_id and center_inside(xyxy[j], pbox) for j in range(len(cls))):
                    ppe_hits[c_name] += 1

        if save_video:
            frame = r.plot()
            if writer is None:
                import cv2
                h, w = frame.shape[:2]
                out = os.path.join(OUT_DIR, os.path.splitext(os.path.basename(path))[0] + "_model5.mp4")
                writer = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), 25, (w, h))
            writer.write(frame)
    if writer is not None:
        writer.release()

    # Drop rate: for tracks that live >= 10 frames, how many frames inside
    # their lifespan was the person NOT detected (a "flicker" miss)
    lifespan, seen = 0, 0
    for fr in track_frames.values():
        if len(fr) < 10:
            continue
        lifespan += fr[-1] - fr[0] + 1
        seen += len(fr)
    drop = 1 - seen / lifespan if lifespan else float("nan")
    short_tracks = sum(1 for fr in track_frames.values() if len(fr) < 10)

    return {
        "video": os.path.basename(path),
        "frames": frames,
        "person_frames": person_frames,
        "tracks": len(track_frames),
        "short_tracks": short_tracks,
        "drop_rate": drop,
        **{f"{n}_rate": (ppe_hits[n] / person_frames if person_frames else float("nan"))
           for n in PPE_FOR_PERSON},
    }


# ------------------------------------------------------------
# REPORT
# ------------------------------------------------------------

def pct(x):
    return "-" if x != x else f"{100 * x:.0f} %"


def write_report(img_res, video_rows, backend_conf):
    lines = [f"# Utvärdering av model5 (imgsz {IMGSZ}{', SAHI 2x2' if SAHI else ''})", ""]
    if img_res:
        names, gt_count, gt_size_count, per_conf, n_img = img_res
        lines += [f"## Del 1: testbilder ({n_img} bilder, IoU ≥ {IOU_MATCH})", "",
                  "Missar = andel riktiga objekt som modellen inte hittar.", ""]

        # Overview over thresholds
        lines += ["### Missar och falsklarm per konfidensgräns (alla klasser)", "",
                  "| Gräns | Hittade | Missade | Missar % | Falsklarm |", "|---|---|---|---|---|"]
        total = sum(gt_count.values())
        for conf, (tp, fp, _) in per_conf.items():
            t, f = sum(tp.values()), sum(fp.values())
            mark = " ← backend" if abs(conf - backend_conf) < 1e-6 else ""
            lines.append(f"| {conf}{mark} | {t} | {total - t} | {pct((total - t) / total)} | {f} |")
        lines.append("")

        # Per class at backend conf
        conf = min(per_conf, key=lambda c: abs(c - backend_conf))
        tp, fp, missed_size = per_conf[conf]
        lines += [f"### Per klass vid gräns {conf}", "",
                  "| Klass | Antal | Missar % | Falsklarm | Missar liten | Missar mellan | Missar stor |",
                  "|---|---|---|---|---|---|---|"]
        rows = []
        for c in sorted(gt_count, key=lambda c: -gt_count[c]):
            n = gt_count[c]
            miss = (n - tp[c]) / n if n else float("nan")
            by_size = []
            for b, _, _ in SIZE_BUCKETS:
                nb = gt_size_count[(c, b)]
                by_size.append(f"{pct(missed_size[(c, b)] / nb)} ({nb})" if nb else "-")
            lines.append(f"| {names[c]} | {n} | {pct(miss)} | {fp[c]} | " + " | ".join(by_size) + " |")
            rows.append([names[c], n, tp[c], n - tp[c], fp[c]])
        lines += ["", "Storlek = boxens yta i bilden: liten < 0,5 %, mellan 0,5–5 %, stor > 5 %. "
                  "Talet i parentes är antal objekt.", ""]

        with open(os.path.join(OUT_DIR, "per_class.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["class", "gt", "hits", "misses", "false_alarms"])
            w.writerows(rows)

    if video_rows:
        lines += [f"## Del 2: videor (gräns {backend_conf}, utan facit)", "",
                  "Tappfrekvens = andel bildrutor där en spårad person inte hittas fast hen "
                  "fortfarande är i bild. Hjälm/väst = andel person-rutor där utrustningen hittas.", "",
                  "| Video | Rutor | Personer (spår) | Korta spår | Tappfrekvens | Hjälm hittad | Väst hittad |",
                  "|---|---|---|---|---|---|---|"]
        for v in video_rows:
            lines.append(f"| {v['video']} | {v['frames']} | {v['tracks']} | {v['short_tracks']} | "
                         f"{pct(v['drop_rate'])} | {pct(v['helmet_rate'])} | {pct(v['safety_vest_rate'])} |")
        lines += ["", "Korta spår (< 10 rutor) är ofta falsklarm eller en person som bytt id.", ""]
        with open(os.path.join(OUT_DIR, "videos.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(video_rows[0].keys()))
            w.writeheader()
            w.writerows(video_rows)

    path = os.path.join(OUT_DIR, "report.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n".join(lines))
    print(f"\nSaved: {path}")


def backend_confidence(default=0.3):
    import json
    try:
        with open(os.path.join(ROOT, "backend", "settings.json"), encoding="utf-8") as f:
            return float(json.load(f).get("DETECTION", {}).get("confidence", default))
    except (OSError, ValueError):
        return default


def main():
    p = argparse.ArgumentParser(description="How much does model5 miss?")
    p.add_argument("--weights", default=DEFAULT_WEIGHTS)
    p.add_argument("--data-root", help="dataset folder with images/test and labels/test")
    p.add_argument("--videos", help="folder with .mp4 files")
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--device", default="0")
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--skip-videos", action="store_true")
    p.add_argument("--save-video", action="store_true", help="write annotated videos")
    p.add_argument("--limit", type=int, help="only the first N test images (quick check)")
    p.add_argument("--max-frames", type=int, default=1500,
                   help="frames per video (0 = all); CPU runs ~1 frame/s")
    p.add_argument("--sahi", action="store_true",
                   help="sliced inference: whole image + 2x2 overlapping tiles (~5x slower)")
    p.add_argument("--out", help="output folder (default results/eval_model5, or _<imgsz> if not 640)")
    args = p.parse_args()

    global OUT_DIR
    if args.out:
        OUT_DIR = args.out
    else:
        if args.imgsz != 640:
            OUT_DIR = f"{OUT_DIR}_{args.imgsz}"
        if args.sahi:
            OUT_DIR = f"{OUT_DIR}_sahi"
    os.makedirs(OUT_DIR, exist_ok=True)
    global IMGSZ, SAHI
    IMGSZ = args.imgsz
    SAHI = args.sahi
    model = YOLO(args.weights)
    conf = backend_confidence()

    img_res = eval_images(model, args.data_root, args.imgsz, args.device, args.batch, args.limit, args.sahi) \
        if args.data_root else None
    if img_res:
        write_report(img_res, [], conf)  # save image results before the slow video part

    video_rows = []
    if args.videos and not args.skip_videos:
        vids = sorted(glob.glob(os.path.join(args.videos, "*.mp4")))
        for i, v in enumerate(vids, 1):
            print(f"[2/2] video {i}/{len(vids)}: {os.path.basename(v)}")
            model = YOLO(args.weights)  # fresh tracker state per video
            video_rows.append(eval_video(model, v, conf, args.imgsz, args.device, args.save_video,
                                         args.max_frames or None))

    write_report(img_res, video_rows, conf)


if __name__ == "__main__":
    main()
