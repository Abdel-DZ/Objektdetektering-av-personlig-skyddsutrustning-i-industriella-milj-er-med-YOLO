# realtime/device.py

# ------------------------------------------------------------
# GPU / CPU SELECTION
# DETECTION.device in settings.json: "auto" (GPU if there is one),
# "gpu" or "cpu". Older values: None = auto, "0" = gpu.
#
# Why CUDA_MODULE_LOADING=LAZY (set in main.py before anything else):
# torch.cuda.is_available() starts the CUDA driver. If that happens
# before torch's own CUDA start-up has set lazy loading (ultralytics
# calls is_available() first), the driver loads EVERY GPU kernel up
# front: +2.5 GB RAM. On a 7 GB laptop that ran out of memory and
# crashed in cuDNN ("access violation", "fatal: Memory allocation
# failure"). With lazy loading CUDA costs ~0.2 GB and runs stably.
# ------------------------------------------------------------

import logging
import os

# Also here, for scripts that use the pipeline without main.py.
# Only has an effect if CUDA has not been started yet.
os.environ.setdefault("CUDA_MODULE_LOADING", "LAZY")

logger = logging.getLogger(__name__)

_cuda_started = False


def normalize(setting) -> str:
    s = str(setting).strip().lower() if setting is not None else "auto"
    if s in ("cpu",):
        return "cpu"
    if s in ("gpu", "cuda", "0", "cuda:0"):
        return "gpu"
    return "auto"


def start_cuda() -> None:
    """Create the CUDA context once, before any model uses the GPU."""
    global _cuda_started
    if _cuda_started:
        return
    import torch
    torch.zeros(1, device="cuda")
    torch.cuda.synchronize()
    _cuda_started = True


def resolve_device(setting):
    """
    Returns (device, label): device is passed to YOLO (0 = first GPU,
    "cpu"); label is shown in the app, e.g. "GPU: NVIDIA GeForce RTX 3050".
    Falls back to CPU when there is no usable GPU.
    """
    mode = normalize(setting)
    if mode == "cpu":
        return "cpu", "CPU"
    try:
        import torch
        if not torch.cuda.is_available():
            return "cpu", "CPU (ingen GPU hittades)"
        start_cuda()
        return 0, f"GPU: {torch.cuda.get_device_name(0)}"
    except Exception as e:
        logger.error(f"GPU could not be started, using CPU: {e}")
        return "cpu", "CPU (GPU kunde inte startas)"


def gpu_available() -> bool:
    try:
        import torch
        return torch.cuda.is_available()
    except Exception:
        return False
