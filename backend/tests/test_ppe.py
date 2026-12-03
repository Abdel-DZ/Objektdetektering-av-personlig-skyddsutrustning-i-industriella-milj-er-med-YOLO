from engine.objects import match_objects
from engine.ppe import check_ppe_for_person


def test_helmet_only_counts_for_person_wearing_it(obj):
    objects = [
        obj(1, "person", 0, 0, 100, 300),
        obj(2, "person", 500, 0, 600, 300),
        obj(3, "helmet", 40, 0, 60, 30),
        obj(4, "vest", 30, 80, 70, 150),
    ]
    rel = match_objects(objects)
    assert check_ppe_for_person(1, rel, ["helmet", "vest"]) == []
    assert check_ppe_for_person(2, rel, ["helmet", "vest"]) == ["helmet", "vest"]


def test_ppe_with_same_track_id_as_person_is_not_the_person(obj):
    # helmet far away has the same tracking id as person 2
    objects = [obj(2, "person", 500, 0, 600, 300), obj(2, "helmet", 40, 0, 60, 30)]
    assert check_ppe_for_person(2, match_objects(objects), ["helmet"]) == ["helmet"]


def test_machine_relations_are_kept(obj):
    objects = [obj(1, "person", 0, 0, 100, 300), obj(9, "machine", 800, 0, 900, 100)]
    assert any(r["class2"] == "machine" for r in match_objects(objects))
