# engine/objects.py

# ------------------------------------------------------------
# OBJECT EXTRACTION MODULE
# Converts YOLO detections into structured object dictionaries.
# ------------------------------------------------------------

import numpy as np

# Extract objects from YOLO results
# Returns list of dictionaries with bounding box coordinates and PPE status

def extract_objects_from_yolo(results, model, id_map=None):
    objects = []

    # YOLO may return empty list
    if not results:
        return objects

    # YOLO returns a list; we use the first result
    r = results[0]

    # If no detections exist or boxes is empty
    if r.boxes is None or len(r.boxes) == 0:
        return objects

    # Loop through detected boxes
    for box in r.boxes:

        # Tracking ID (or -1 if missing) - SAFE VERSION with error handling
        obj_id = -1
        if box.id is not None:
            try:
                # Try with [0] first (tensor format)
                obj_id = int(box.id[0])
            except:
                try:
                    # Fallback without [0] (scalar format)
                    obj_id = int(box.id)
                except:
                    obj_id = -1

        # Class index and name
        cls_id = int(box.cls[0])
        class_name = model.names[cls_id]

        # ------------------------------------------------------------
        # CLASS NORMALIZATION (MODEL5 → ENGINE EXPECTED NAMES)
        # ------------------------------------------------------------
        if class_name == "machinery":
            class_name = "machine"
        elif class_name == "safety_vest":
            class_name = "vest"
        elif class_name == "face_mask":
            class_name = "mask"
        # ------------------------------------------------------------
        # REPLACE YOLO ID WITH STABLE DEEPSORT ID FOR PERSONS
        # Falls back to YOLO ID if no DeepSORT match found
        # ------------------------------------------------------------
        if class_name.lower() == "person" and id_map is not None and obj_id != -1:
            if obj_id in id_map:
                obj_id = id_map[obj_id]
            else:
                # Not yet confirmed by the tracker: a temporary negative id,
                # so it can never collide with a person id (1, 2, 3 ...)
                obj_id = -2 - obj_id

        # Confidence score
        conf = float(box.conf[0])

        # Bounding box coordinates (x1, y1, x2, y2)
        x1, y1, x2, y2 = box.xyxy[0].tolist()

        # Convert to x, y, width, height format for frontend
        x = float(x1)
        y = float(y1)
        w = float(x2 - x1)
        h = float(y2 - y1)

        # Center point (keep for relation calculations)
        center = np.array([(x1 + x2) / 2, (y1 + y2) / 2])

        # Determine PPE status based on class name
        # Modify this logic based on your actual PPE detection classes
        has_ppe = False
        if "helmet" in class_name.lower() or "vest" in class_name.lower() or "ppe" in class_name.lower():
            has_ppe = True
        elif class_name.lower() == "person":
            has_ppe = False  # Default to False unless proven otherwise

        # Store object with all needed attributes
        objects.append({
            "id": obj_id,
            "class": class_name,
            "label": f"{class_name}_{obj_id}" if obj_id != -1 else class_name,
            "x": x,
            "y": y,
            "w": w,
            "h": h,
            "center": center,
            "conf": conf,
            "cls_id": cls_id,       # for the box colour (engine/drawing.py)
            "has_ppe": has_ppe,
            "bbox": np.array([x1, y1, x2, y2])  # Keep original for compatibility
        })

    return objects


# OBJECT RELATION MODULE
# Computes pairwise relations between detected objects.
# Used by rules, PPE checks and risk-zone evaluation.

PPE_CLASSES = {"helmet", "vest", "gloves", "goggles", "mask", "safety_shoes", "ear_protection"}

# Margin around a person's box (fraction of width/height) that still counts as "worn"
PPE_BOX_MARGIN = 0.15


def ppe_belongs_to_person(person, item, margin=PPE_BOX_MARGIN):
    """True if the PPE item's center lies inside the person's (slightly expanded) box."""
    x1, y1, x2, y2 = person["bbox"]
    mx = (x2 - x1) * margin
    my = (y2 - y1) * margin
    cx, cy = item["center"]
    return (x1 - mx) <= cx <= (x2 + mx) and (y1 - my) <= cy <= (y2 + my)


def match_objects(objects):
    relations = []

    # Loop through all object pairs
    for i, obj1 in enumerate(objects):
        for j, obj2 in enumerate(objects):
            if i == j:
                continue

            # Person <-> PPE: only relate if the item is on that person,
            # otherwise one helmet in the frame counts for everyone
            if obj1["class"] == "person" and obj2["class"] in PPE_CLASSES:
                if not ppe_belongs_to_person(obj1, obj2):
                    continue
            elif obj2["class"] == "person" and obj1["class"] in PPE_CLASSES:
                if not ppe_belongs_to_person(obj2, obj1):
                    continue

            # Compute Euclidean distance between centers
            dist = float(np.linalg.norm(obj1["center"] - obj2["center"]))

            # Store relation entry
            relations.append({
                "obj1": obj1["id"],
                "obj2": obj2["id"],
                "class1": obj1["class"],
                "class2": obj2["class"],
                "distance": dist
            })

    return relations