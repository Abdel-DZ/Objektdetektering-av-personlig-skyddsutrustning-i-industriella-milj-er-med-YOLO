# engine/rules.py

# ------------------------------------------------------------
# RULES MODULE
# Implements safety rules exactly as defined in the notebook.
# ------------------------------------------------------------


def check_person_near_machine(frame_state, distance_threshold=150):
    alerts = []
    relations = frame_state["relations"]

    for rel in relations:
        class1 = rel["class1"]
        class2 = rel["class2"]

        if (class1 == "person" and class2 == "machine") or \
           (class1 == "machine" and class2 == "person"):

            if rel["distance"] <= distance_threshold:
                alerts.append({
                    "type": "person_near_machine",
                    "severity": "danger",
                    "description": f"Person {rel['obj1']} detected too close to a machine.",
                    "obj1": rel["obj1"],
                    "obj2": rel["obj2"],
                    "distance": rel["distance"]
                })

    return alerts


def evaluate_frame_rules(frame_state):
    alerts = []
    alerts.extend(check_person_near_machine(frame_state))
    return alerts
