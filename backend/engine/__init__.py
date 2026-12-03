# engine/__init__.py

# ------------------------------------------------------------
# SAFETY ENGINE PACKAGE
# Exposes core engine modules for external imports.
# ------------------------------------------------------------

from .objects import extract_objects_from_yolo
from .frame_state import build_frame_state
from .rules import evaluate_frame_rules
from .ppe import evaluate_ppe
from .risk_zones import evaluate_risk_zones
from .alerts import evaluate_all_alerts
# run_safety_engine lives in engine.engine (imported there directly);
# not imported here so the light modules work without OpenCV/YOLO installed.
