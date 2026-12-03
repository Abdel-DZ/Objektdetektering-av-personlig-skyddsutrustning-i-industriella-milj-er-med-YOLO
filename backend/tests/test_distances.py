import pytest

from engine.geometry import box_gap_px, person_machine_distance_m
from engine.risk_zones import check_dynamic_machine_zones
from engine.rules import check_person_near_machine

DIST = {"person_height_m": 1.7, "pixels_per_meter": None,
        "machine_critical_m": 2.0, "machine_danger_m": 5.0}


def severities(objects):
    fs = {"objects": objects}
    return [a["severity"] for a in
            check_dynamic_machine_zones(fs, DIST) + check_person_near_machine(fs, DIST)]


def test_box_gap():
    assert box_gap_px((0, 0, 10, 10), (5, 5, 20, 20)) == 0
    assert box_gap_px((0, 0, 10, 10), (13, 14, 20, 20)) == pytest.approx(5.0)


@pytest.mark.parametrize("gap_px,expected", [
    (50, ["critical"]), (150, ["critical"]), (300, ["danger"]), (600, []),
])
def test_thresholds_in_meters(obj, gap_px, expected):
    # person is 170 px tall -> 100 px per meter
    machine = obj(9, "machine", 500, 100, 900, 400)
    person = obj(1, "person", 500 - gap_px - 60, 230, 500 - gap_px, 400)
    assert severities([person, machine]) == expected


def test_small_far_person_is_not_near(obj):
    machine = obj(9, "machine", 500, 100, 900, 400)
    person = obj(1, "person", 330, 366, 350, 400)   # 34 px tall, 150 px gap = 7.5 m
    assert person_machine_distance_m(person, machine, DIST) == pytest.approx(7.5)
    assert severities([person, machine]) == []
