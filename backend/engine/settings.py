# engine/settings.py

# ------------------------------------------------------------
# ENGINE SETTINGS
# Reads backend/settings.json once and re-reads it only when the file
# changes on disk (e.g. after the PPE profile is switched), instead of
# opening the file for every video frame.
# ------------------------------------------------------------

import json
import os
import logging

logger = logging.getLogger(__name__)

SETTINGS_PATH = os.path.join(os.path.dirname(__file__), "..", "settings.json")

DEFAULT_REQUIRED_PPE = ["helmet", "vest"]

# Defaults used when a key is missing from settings.json
DEFAULT_DETECTION = {
    "model_path": "models/model5.pt",
    "confidence": 0.3,
    "camera_source": 0,
    "device": "auto",  # "auto" (GPU if available), "gpu" or "cpu", see realtime/device.py
    # Frames analysed per second and camera (0 = as many as possible).
    # The GPU's total speed is shared by all cameras (RTX 3050: ~50 frames/s
    # in total), so a cap leaves room for more cameras. 10/s is plenty for PPE.
    "max_fps": 10,
    # Sliced inference for small / far-away objects (realtime/sahi.py).
    # ~5x slower: only for a GPU / Jetson. Uses its own confidence.
    "sahi": {"enabled": False, "grid": 2, "overlap": 0.2, "confidence": 0.4},
    # Same-day re-identification (realtime/reid.py): a person who leaves
    # and comes back keeps their id. Higher threshold = stricter match.
    "reid": {"enabled": True, "match_threshold": 0.95, "min_gap_seconds": 0.5},
}

# Claude checks each new PPE alarm on a crop of the person (engine/ai_review.py).
# Needs ANTHROPIC_API_KEY (e.g. in backend/.env). Off until switched on.
DEFAULT_AI_REVIEW = {
    "enabled": False,
    "model": "claude-haiku-5-5",
    "max_per_hour": 200,   # hard cap on calls, protects the bill
}

DEFAULT_ALERTS = {
    "min_frames": 5,           # frames in a row before a warning/danger alert
    "critical_min_frames": 2,  # faster for critical (machine danger zone)
    "grace_frames": 3,         # frames an alert may disappear before it is cleared
}

DEFAULT_DISTANCES = {
    "person_height_m": 1.7,     # used to convert pixels to meters per person
    "pixels_per_meter": None,   # set for a calibrated fixed camera to override
    "machine_critical_m": 2.0,  # person this close to a machine -> critical
    "machine_danger_m": 5.0,    # person this close to a machine -> danger
}

_cache = {"mtime": None, "data": {}}


def get_settings() -> dict:
    """Return settings.json as a dict (cached until the file changes)."""
    try:
        mtime = os.path.getmtime(SETTINGS_PATH)
    except OSError:
        logger.error("settings.json not found, using defaults.")
        return {}

    if mtime != _cache["mtime"]:
        try:
            with open(SETTINGS_PATH, encoding="utf-8") as f:
                _cache["data"] = json.load(f)
            _cache["mtime"] = mtime
        except json.JSONDecodeError:
            logger.error("settings.json is malformed, keeping previous settings.")

    return _cache["data"]


def profile_keys() -> list:
    return list(get_settings().get("PPE_PROFILES", {}).get("profiles", {}).keys())


def load_active_profile(profile_key=None) -> dict:
    """PPE profile: {"active_profile", "profile_name", "required_ppe"}.
    profile_key: a camera's own profile; None = the global active one."""
    profiles = get_settings().get("PPE_PROFILES", {})
    active = profile_key or profiles.get("active_profile", "default")
    profile = profiles.get("profiles", {}).get(active)

    if not profile or not profile.get("required_ppe"):
        logger.warning(f"PPE profile '{active}' missing or empty, falling back to default.")
        return {"active_profile": "default", "profile_name": "Default",
                "required_ppe": list(DEFAULT_REQUIRED_PPE)}

    return {
        "active_profile": active,
        "profile_name": profile.get("name", active),
        "required_ppe": profile["required_ppe"],
    }


def load_required_ppe() -> list:
    return load_active_profile()["required_ppe"]


def get_detection_settings() -> dict:
    """Model path, confidence threshold and camera source."""
    det = {**DEFAULT_DETECTION, **get_settings().get("DETECTION", {})}
    det["sahi"] = {**DEFAULT_DETECTION["sahi"], **(det.get("sahi") or {})}
    det["reid"] = {**DEFAULT_DETECTION["reid"], **(det.get("reid") or {})}
    return det


def get_ai_review_settings() -> dict:
    """AI review of alarms: enabled, model, max_per_hour."""
    return {**DEFAULT_AI_REVIEW, **get_settings().get("AI_REVIEW", {})}


def get_alert_settings() -> dict:
    """Temporal filter settings for alerts."""
    return {**DEFAULT_ALERTS, **get_settings().get("ALERTS", {})}


def get_distance_settings() -> dict:
    """Distance thresholds (meters) for person/machine rules."""
    return {**DEFAULT_DISTANCES, **get_settings().get("DISTANCES", {})}
