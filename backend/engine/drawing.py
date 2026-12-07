# engine/drawing.py

# ------------------------------------------------------------
# BOXES ON THE LIVE PICTURE
# Drawn with YOLO's own Annotator, so they look like YOLO's plot(),
# but a person is labelled with OUR person number (the same as in the
# warnings and the log, e.g. "id:5 person 0.87"), not YOLO's internal
# track counter that keeps growing (id:898).
#
#   person, PPE missing (confirmed)  -> red
#   person, OK                       -> green
#   person not yet confirmed         -> grey, no number
#   helmet / vest / ...              -> YOLO's colour for that class
# ------------------------------------------------------------

RED = (0, 0, 255)          # BGR
GREEN = (0, 170, 0)
GREY = (128, 128, 128)


def _number(pid):
    try:
        return int(pid)
    except (TypeError, ValueError):
        return 0


def person_label(obj):
    if _number(obj["id"]) > 0:
        return f"id:{obj['id']} person {obj['conf']:.2f}"
    return f"person {obj['conf']:.2f}"


def draw_boxes(frame, objects, persons):
    """frame: BGR picture (not changed). Returns a new picture with boxes."""
    from ultralytics.utils.plotting import Annotator, colors   # heavy, load when used

    ok_by_id = {p["id"]: p["ppe"] for p in persons}
    annotator = Annotator(frame.copy())
    # PPE items first, so the person boxes and numbers stay on top
    for obj in sorted(objects, key=lambda o: o["class"] == "person"):
        box = [obj["x"], obj["y"], obj["x"] + obj["w"], obj["y"] + obj["h"]]
        if obj["class"] == "person":
            if _number(obj["id"]) <= 0:
                color = GREY
            else:
                color = GREEN if ok_by_id.get(obj["id"], True) else RED
            annotator.box_label(box, person_label(obj), color=color)
        else:
            annotator.box_label(box, f"{obj['class']} {obj['conf']:.2f}",
                                color=colors(obj.get("cls_id", 0), True))
    return annotator.result()
