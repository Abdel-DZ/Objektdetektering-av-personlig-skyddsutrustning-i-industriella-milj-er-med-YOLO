# scripts/train_recall.py

# ------------------------------------------------------------
# TRAINING FOCUSED ON RECALL
# For a safety system a missed person or a missed "no helmet" is worse
# than a false alarm, so this script:
#   1. fine-tunes from the current best model (model5) instead of
#      starting over,
#   2. trains at a higher resolution so small / distant people are
#      found,
#   3. uses augmentation for real site conditions (light, scale, blur),
#   4. reports RECALL PER CLASS at the confidence the backend actually
#      uses (settings.json DETECTION.confidence), not just mAP.
#
# Usage (from scripts/):
#   python train_recall.py                              # defaults below
#   python train_recall.py --model yolov8s.pt --imgsz 960 --epochs 150
#   python train_recall.py --eval-only --weights runs/detect/model6/weights/best.pt
#
# Biggest gain usually comes from DATA, not settings: add images from
# real sites (dusk, rain, dust, people far away / from behind) and
# "hard negatives" (caps, yellow jackets that are not vests).
# ------------------------------------------------------------

import argparse
import json
import os

from ultralytics import YOLO

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(HERE, "..", "backend", "settings.json")

# Classes the safety engine depends on; recall below target is flagged
KEY_CLASSES = ["person", "helmet", "safety_vest", "machinery"]
RECALL_TARGET = 0.85


def backend_confidence(default=0.3):
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            return float(json.load(f).get("DETECTION", {}).get("confidence", default))
    except (OSError, ValueError):
        return default


def train(args):
    model = YOLO(args.model)
    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        workers=2,
        amp=True,
        patience=30,          # stop when val stops improving
        cos_lr=True,
        close_mosaic=15,      # last epochs on real-looking (non-mosaic) images
        # Augmentation for site conditions
        hsv_v=0.5,            # dark / bright scenes
        hsv_s=0.6,
        scale=0.6,            # people near and far
        degrees=5.0,
        translate=0.15,
        fliplr=0.5,
        mosaic=1.0,
        mixup=0.1,
        copy_paste=0.1,
        name=args.name,
        plots=True,
    )
    return os.path.join(model.trainer.save_dir, "weights", "best.pt")


def evaluate(weights, data, imgsz, device):
    conf = backend_confidence()
    model = YOLO(weights)
    metrics = model.val(data=data, imgsz=imgsz, conf=conf, device=device, split="test")

    names = model.names
    recall = metrics.box.r  # per class, at the given conf
    print(f"\nRecall per class at conf={conf} (backend setting):")
    for idx, cls_idx in enumerate(metrics.box.ap_class_index):
        name = names[int(cls_idx)]
        r = float(recall[idx])
        flag = "  <-- below target" if name in KEY_CLASSES and r < RECALL_TARGET else ""
        print(f"  {name:15s} {r:.3f}{flag}")
    print(f"\nmAP50={metrics.box.map50:.3f}  mAP50-95={metrics.box.map:.3f}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", default="runs/detect/model5/weights/best.pt",
                   help="start weights (fine-tune) or e.g. yolov8s.pt / yolov8m.pt")
    p.add_argument("--data", default="../config/data5.yaml")
    p.add_argument("--epochs", type=int, default=120)
    p.add_argument("--imgsz", type=int, default=960)
    p.add_argument("--batch", type=int, default=8)
    p.add_argument("--device", default="0")
    p.add_argument("--name", default="model6_recall")
    p.add_argument("--eval-only", action="store_true")
    p.add_argument("--weights", help="weights to evaluate with --eval-only")
    args = p.parse_args()

    weights = args.weights if args.eval_only else train(args)
    if not weights:
        p.error("--eval-only needs --weights")
    evaluate(weights, args.data, args.imgsz, args.device)


if __name__ == "__main__":
    main()
