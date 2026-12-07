# Tests for same-day person re-identification

from datetime import date

import numpy as np

from realtime.reid import PersonGallery, appearance_feature


def person(top, middle, bottom, h=120, w=40, noise=0, seed=0):
    """Fake BGR person crop: head / upper body / legs colours."""
    rng = np.random.default_rng(seed)
    img = np.zeros((h, w, 3), dtype=np.float32)
    img[: h // 3] = top
    img[h // 3: 2 * h // 3] = middle
    img[2 * h // 3:] = bottom
    img += rng.normal(0, noise, img.shape)
    return np.clip(img, 0, 255).astype(np.uint8)


ORANGE_VEST_JEANS = ((200, 200, 200), (0, 140, 255), (130, 60, 20))
RED_SHIRT_BLACK = ((200, 200, 200), (30, 30, 220), (20, 20, 20))


def test_same_clothes_similar_other_clothes_not():
    a1 = appearance_feature(person(*ORANGE_VEST_JEANS, noise=8, seed=1))
    a2 = appearance_feature(person(*ORANGE_VEST_JEANS, h=90, w=30, noise=8, seed=2))
    b = appearance_feature(person(*RED_SHIRT_BLACK, noise=8, seed=3))
    assert float(a1 @ a2) > 0.9
    assert float(a1 @ b) < 0.8


def test_too_small_crop_has_no_feature():
    assert appearance_feature(np.zeros((2, 2, 3), dtype=np.uint8)) is None


def test_returning_person_gets_old_id():
    g = PersonGallery()
    a = appearance_feature(person(*ORANGE_VEST_JEANS, noise=8, seed=1))
    b = appearance_feature(person(*RED_SHIRT_BLACK, noise=8, seed=2))
    assert g.assign("t1", a, now=0.0) == 1
    assert g.assign("t2", b, now=0.0) == 2
    # Person 1 walks out; DeepSORT gives a new track when they come back
    a_back = appearance_feature(person(*ORANGE_VEST_JEANS, noise=8, seed=9))
    assert g.assign("t7", a_back, now=60.0) == 1


def test_two_people_in_view_never_share_an_id():
    g = PersonGallery()
    a = appearance_feature(person(*ORANGE_VEST_JEANS, seed=1))
    assert g.assign("t1", a, now=10.0) == 1
    # Look-alike appears while person 1 is still in view -> a new person
    assert g.assign("t2", a, now=10.0) == 2


def test_new_day_starts_from_scratch():
    day = [date(2026, 12, 4)]
    g = PersonGallery(today_fn=lambda: day[0])
    a = appearance_feature(person(*ORANGE_VEST_JEANS, seed=1))
    b = appearance_feature(person(*RED_SHIRT_BLACK, seed=2))
    g.assign("t1", a, now=0.0)
    g.assign("t2", b, now=0.0)
    day[0] = date(2026, 12, 5)
    assert g.assign("t9", a, now=100.0) == 1
    assert g.features.keys() == {1}


def test_tracker_loses_person_for_a_moment_same_number():
    # Webcam case: DeepSORT starts a new track while the person is still
    # there. The old number is not used by any other box -> same number.
    g = PersonGallery()
    a = appearance_feature(person(*ORANGE_VEST_JEANS, seed=1))
    assert g.assign("t1", a, now=10.0, box=(100, 50, 200, 350), taken=set()) == 1
    a2 = appearance_feature(person(*ORANGE_VEST_JEANS, noise=12, seed=5))
    assert float(a @ a2) < 0.95          # colours alone would give a new number
    assert g.assign("t2", a2, now=10.1, box=(110, 55, 210, 355), taken=set()) == 1


def test_same_place_but_clearly_someone_else_new_number():
    g = PersonGallery()
    a = appearance_feature(person(*ORANGE_VEST_JEANS, seed=1))
    b = appearance_feature(person(*RED_SHIRT_BLACK, seed=2))
    g.assign("t1", a, now=10.0, box=(100, 50, 200, 350), taken=set())
    assert g.assign("t2", b, now=10.5, box=(100, 50, 200, 350), taken=set()) == 2


def test_number_never_given_to_two_boxes_in_one_picture():
    g = PersonGallery()
    a = appearance_feature(person(*ORANGE_VEST_JEANS, seed=1))
    assert g.assign("t1", a, now=10.0, box=(100, 50, 200, 350), taken=set()) == 1
    # Look-alike right next to person 1, who is in the same picture
    assert g.assign("t2", a, now=10.1, box=(120, 50, 220, 350), taken={1}) == 2


def test_far_away_after_a_while_uses_looks_not_place():
    g = PersonGallery()
    a = appearance_feature(person(*ORANGE_VEST_JEANS, seed=1))
    g.assign("t1", a, now=0.0, box=(0, 0, 100, 300), taken=set())
    # Comes back 60 s later on the other side of the picture
    assert g.assign("t5", a, now=60.0, box=(900, 0, 1000, 300), taken=set()) == 1
