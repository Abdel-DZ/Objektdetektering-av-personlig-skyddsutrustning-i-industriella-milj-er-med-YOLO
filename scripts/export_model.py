# scripts/export_model.py

# ------------------------------------------------------------
# EXPORT MODEL FOR DEPLOYMENT
#   onnx      - portable, runs on CPU/GPU anywhere (ONNX Runtime)
#   engine    - TensorRT, fastest on NVIDIA (Jetson Orin, RTX).
#               MUST be run on the target device itself: a TensorRT
#               engine built on a PC does not work on a Jetson.
#   openvino  - Intel CPUs / iGPUs (industrial PCs without NVIDIA)
#
# Usage (from scripts/):
#   python export_model.py --format onnx
#   python export_model.py --format engine --half          # on the Jetson
#   python export_model.py --format engine --int8 --data ../config/data5.yaml
#
# Then point the backend at the file:
#   settings.json -> DETECTION.model_path = "models/model5.engine"
# (Ultralytics loads .pt, .onnx and .engine the same way.)
# ------------------------------------------------------------

import argparse
import os
import shutil

from ultralytics import YOLO

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND_MODELS = os.path.join(HERE, "..", "backend", "models")


def main():
    p = argparse.ArgumentParser(description="Export a YOLO model for deployment")
    p.add_argument("--weights", default=os.path.join(BACKEND_MODELS, "model5.pt"))
    p.add_argument("--format", default="onnx", choices=["onnx", "engine", "openvino", "torchscript"])
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--half", action="store_true", help="FP16 (TensorRT/GPU), ~2x faster")
    p.add_argument("--int8", action="store_true", help="INT8 (TensorRT), needs --data for calibration")
    p.add_argument("--data", help="dataset yaml for INT8 calibration")
    p.add_argument("--device", default="0")
    p.add_argument("--copy-to-backend", action="store_true",
                   help="copy the exported file into backend/models/")
    args = p.parse_args()

    if args.int8 and not args.data:
        p.error("--int8 needs --data for calibration images")

    model = YOLO(args.weights)
    out = model.export(
        format=args.format,
        imgsz=args.imgsz,
        half=args.half,
        int8=args.int8,
        data=args.data,
        device=args.device,
        simplify=args.format == "onnx",
    )
    print(f"Exported: {out}")

    if args.copy_to_backend and out and os.path.isfile(out):
        dest = os.path.join(BACKEND_MODELS, os.path.basename(out))
        shutil.copy2(out, dest)
        print(f"Copied to {dest} - set DETECTION.model_path in settings.json")


if __name__ == "__main__":
    main()
