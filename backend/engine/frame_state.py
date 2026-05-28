# engine/frame_state.py

# ------------------------------------------------------------
# FRAME STATE MODULE
# Stores all objects and relations for the current frame.
# ------------------------------------------------------------

import time

# Build frame-state structure
# Matches the exact dictionary format from the notebook
# Now includes frame metadata for alert generation

def build_frame_state(objects, relations, frame_id=0, timestamp=None):
    """
    Builds frame state with objects, relations and frame metadata.
    
    Args:
        objects: List of detected objects with PPE status
        relations: List of object relations
        frame_id: Current frame number
        timestamp: Frame timestamp (defaults to current time)
    
    Returns:
        Dictionary with complete frame state including metadata
    """
    
    if timestamp is None:
        timestamp = time.time()
    
    return {
        "objects": objects,
        "relations": relations,
        "frame_id": frame_id,
        "timestamp": timestamp,
        "object_count": len(objects),
        "ppe_compliant_count": sum(1 for obj in objects if obj.get("has_ppe", False)),
        "ppe_violation_count": sum(1 for obj in objects if not obj.get("has_ppe", False))
    }