# engine/geometry.py

# ------------------------------------------------------------
# GEOMETRY — PIXELS TO METERS
# Pixel distances mean different things near and far from the camera.
# Each person's own bounding-box height is used as a ruler: a standing
# adult is about 1.7 m tall, so  pixels_per_meter = box_height / 1.7
# at that person's depth. A fixed, calibrated value can be set instead
# (DISTANCES.pixels_per_meter in settings.json) for a fixed camera.
#
# Limitation: a person who is sitting, crouching or partly hidden looks
# shorter, which makes distances look LARGER than they are. The default
# thresholds are therefore chosen on the cautious side.
# ------------------------------------------------------------

import math


def box_gap_px(b1, b2) -> float:
    """Shortest pixel distance between two boxes (x1, y1, x2, y2); 0 if they overlap."""
    ax1, ay1, ax2, ay2 = b1
    bx1, by1, bx2, by2 = b2
    dx = max(bx1 - ax2, ax1 - bx2, 0.0)
    dy = max(by1 - ay2, ay1 - by2, 0.0)
    return math.hypot(dx, dy)


def pixels_per_meter(person, distances: dict) -> float:
    fixed = distances.get("pixels_per_meter")
    if fixed:
        return float(fixed)
    x1, y1, x2, y2 = person["bbox"]
    height_px = max(float(y2 - y1), 1.0)
    return height_px / float(distances.get("person_height_m", 1.7))


def person_machine_distance_m(person, machine, distances: dict) -> float:
    """Gap in meters between a person's box and a machine's box."""
    gap_px = box_gap_px(person["bbox"], machine["bbox"])
    return gap_px / pixels_per_meter(person, distances)
