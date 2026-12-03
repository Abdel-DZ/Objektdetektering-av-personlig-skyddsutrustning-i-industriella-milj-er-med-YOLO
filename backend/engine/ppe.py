# engine/ppe.py

# ------------------------------------------------------------
# PPE MODULE
# Evaluates PPE compliance exactly as defined in the notebook.
# ------------------------------------------------------------

import logging

# Cached settings loader (re-exported so existing imports keep working)
from .settings import load_required_ppe, load_active_profile  # noqa: F401

logger = logging.getLogger(__name__)


# Check PPE for a single person
# Returns list of missing PPE items

def check_ppe_for_person(person_id, relations, required_ppe):
    found_items = set()

    for rel in relations:
        # Match on id AND class, so a helmet whose tracking id happens to
        # equal the person's id is not mistaken for the person
        if rel["obj1"] == person_id and rel["class1"] == "person":
            other_class = rel["class2"]
        elif rel["obj2"] == person_id and rel["class2"] == "person":
            other_class = rel["class1"]
        else:
            continue

        if other_class in required_ppe:
            found_items.add(other_class)

    missing_items = [item for item in required_ppe if item not in found_items]
    return missing_items


# Evaluate PPE for all persons in the frame
# Returns one alert per person with all missing PPE items listed

def evaluate_ppe(frame_state):
    alerts = []
    objects = frame_state["objects"]
    relations = frame_state["relations"]

    # Load active PPE profile dynamically
    required_ppe = load_required_ppe()

    for obj in objects:
        if obj["class"] != "person":
            continue

        person_id = obj["id"]
        missing = check_ppe_for_person(person_id, relations, required_ppe)

        if missing:
            alerts.append({
                "type": "ppe_missing",
                "severity": "warning",
                "description": f"Person ID:{person_id} missing: {', '.join(missing)}",
                "person_id": person_id,
                "missing_items": missing
            })

    return alerts