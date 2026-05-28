# engine/alerts.py

# ------------------------------------------------------------
# ALERT MANAGEMENT MODULE
# Normalizes, merges and sorts alerts from all safety modules.
# ------------------------------------------------------------

import time
from .ppe import evaluate_ppe
from .rules import evaluate_frame_rules
from .risk_zones import evaluate_risk_zones

# Normalize alert structure
# Ensures consistent formatting across all modules and adds frontend-required fields

def normalize_alert(alert, frame_id=None):
    # Generate a unique ID for the alert
    alert_id = f"alert_{int(time.time() * 1000)}_{hash(str(alert)) % 10000}"
    
    # Get severity with default
    severity = alert.get("severity", "info")
    
    # Get person_id or obj1 as fallback
    person_id = alert.get("person_id", alert.get("obj1", None))
    if person_id is None:
        person_id = "unknown"
    
    # Build description based on alert type
    description = alert.get("description", "")
    if not description:
        alert_type = alert.get("type", "unknown")

        if alert_type == "ppe_missing":   # ← MATCHAR DIN VALDA TYP
            missing = alert.get("missing_items", "PPE")
            description = f"Missing {missing}"

        elif alert_type == "rule_violation":
            description = f"Safety rule violation"

        elif alert_type == "zone_violation":
            zone = alert.get("zone_id", "restricted")
            description = f"Person in {zone} zone"

        else:
            description = f"Safety alert: {alert_type}"
    
    return {
        "id": alert_id,
        "type": alert.get("type", "unknown"),
        "severity": severity,
        "description": description,
        "timestamp": time.time() * 1000,  # milliseconds for JS Date
        "frame_id": frame_id if frame_id is not None else 0,
        "person_id": str(person_id),
        # Keep original fields for internal use
        "obj1": alert.get("obj1", None),
        "obj2": alert.get("obj2", None),
        "missing_items": alert.get("missing_items", None),
        "zone_id": alert.get("zone_id", None),
        "machine_id": alert.get("machine_id", None),
        "distance": alert.get("distance", None)
    }


def merge_alerts(*alert_lists, frame_id=None):
    merged = []
    for alert_list in alert_lists:
        for alert in alert_list:
            merged.append(normalize_alert(alert, frame_id))
    return merged


def sort_alerts(alerts):
    severity_order = {
        "critical": 4,
        "danger": 3,
        "warning": 2,
        "info": 1
    }
    return sorted(alerts, key=lambda a: severity_order.get(a["severity"], 0), reverse=True)


def evaluate_all_alerts(frame_state, static_zones=None):
    frame_id = getattr(frame_state, "frame_id", 0)

    alerts_ppe = evaluate_ppe(frame_state)
    alerts_rules = evaluate_frame_rules(frame_state)
    alerts_zones = evaluate_risk_zones(frame_state, static_zones)

    merged = merge_alerts(alerts_ppe, alerts_rules, alerts_zones, frame_id=frame_id)
    sorted_alerts = sort_alerts(merged)

    return sorted_alerts
