# engine/rules.py

# ------------------------------------------------------------
# RULES MODULE
# Person-near-machine rule, measured in meters (see geometry.py).
# ------------------------------------------------------------

from .geometry import person_machine_distance_m
from .settings import get_distance_settings


def check_person_near_machine(frame_state, distances=None):
    """
    DANGER when a person is within machine_danger_m of a machine but
    farther than machine_critical_m (closer than that is reported as
    CRITICAL by risk_zones.check_dynamic_machine_zones).
    """
    distances = distances or get_distance_settings()
    objects = frame_state["objects"]
    persons = [o for o in objects if o["class"] == "person"]
    machines = [o for o in objects if o["class"] == "machine"]

    alerts = []
    for person in persons:
        for machine in machines:
            d = person_machine_distance_m(person, machine, distances)
            if distances["machine_critical_m"] < d <= distances["machine_danger_m"]:
                alerts.append({
                    "type": "person_near_machine",
                    "severity": "danger",
                    "description": f"Person {person['id']} is {d:.1f} m from a machine.",
                    "person_id": person["id"],
                    "obj1": person["id"],
                    "obj2": machine["id"],
                    "machine_id": machine["id"],
                    "distance": round(d, 2),
                })
    return alerts


def evaluate_frame_rules(frame_state):
    alerts = []
    alerts.extend(check_person_near_machine(frame_state))
    return alerts
