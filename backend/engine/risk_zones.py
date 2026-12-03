# engine/risk_zones.py

# ------------------------------------------------------------
# RISK ZONES MODULE
# Implements static and dynamic risk zones exactly as in notebook.
# ------------------------------------------------------------

from .geometry import person_machine_distance_m
from .settings import get_distance_settings


# Check if a point is inside a polygon
# Uses ray-casting algorithm

def point_in_polygon(point, polygon):
    x, y = point
    inside = False
    n = len(polygon)

    for i in range(n):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % n]

        if ((y1 > y) != (y2 > y)):
            x_intersect = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-6) + x1
            if x < x_intersect:
                inside = not inside

    return inside


# Check static risk zones
# Returns alerts for persons inside polygon zones

def check_static_risk_zones(frame_state, risk_zones):
    alerts = []
    objects = frame_state["objects"]

    for obj in objects:
        if obj["class"] != "person":
            continue

        person_id = obj["id"]
        center = obj["center"]

        for zone_id, polygon in enumerate(risk_zones):
            if point_in_polygon(center, polygon):
                alerts.append({
                    "type": "static_risk_zone",
                    "severity": "danger",
                    "description": "Person inside a static risk zone.",
                    "person_id": person_id,
                    "zone_id": zone_id
                })

    return alerts


# Check dynamic machine danger zones
# CRITICAL when a person is within machine_critical_m (meters) of a machine

def check_dynamic_machine_zones(frame_state, distances=None):
    distances = distances or get_distance_settings()
    alerts = []
    objects = frame_state["objects"]

    persons = [o for o in objects if o["class"] == "person"]
    machines = [o for o in objects if o["class"] == "machine"]

    for machine in machines:
        for person in persons:
            d = person_machine_distance_m(person, machine, distances)
            if d <= distances["machine_critical_m"]:
                alerts.append({
                    "type": "machine_risk_zone",
                    "severity": "critical",
                    "description": f"Person inside machine danger zone ({d:.1f} m).",
                    "person_id": person["id"],
                    "machine_id": machine["id"],
                    "distance": round(d, 2),
                })

    return alerts


# Evaluate all risk zone rules
# Returns combined alerts

def evaluate_risk_zones(frame_state, static_zones=None):
    alerts = []

    if static_zones is not None:
        alerts.extend(check_static_risk_zones(frame_state, static_zones))

    alerts.extend(check_dynamic_machine_zones(frame_state))

    return alerts
