# Tests for sliced (SAHI-style) inference helpers

import numpy as np

from realtime.sahi import (ExtraBox, MergedResult, extra_detections, is_cut, iou,
                           tile_grid)


def test_tile_grid_covers_frame_with_overlap():
    tiles = tile_grid(1000, 600, grid=2, overlap=0.2)
    assert len(tiles) == 4
    assert min(t[0] for t in tiles) == 0 and min(t[1] for t in tiles) == 0
    assert max(t[2] for t in tiles) == 1000 and max(t[3] for t in tiles) == 600
    left, right = tiles[0], tiles[1]
    assert right[0] < left[2]  # tiles overlap horizontally


def test_box_touching_inner_tile_edge_is_cut():
    tile = (0, 0, 555, 333)  # top-left tile of a 1000x600 frame
    assert is_cut((500, 100, 555, 200), tile, 1000, 600)      # right edge = inner
    assert not is_cut((0, 100, 50, 200), tile, 1000, 600)     # left edge = frame edge
    assert not is_cut((100, 100, 200, 200), tile, 1000, 600)  # fully inside


def test_iou():
    assert iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
    assert iou((0, 0, 10, 10), (20, 20, 30, 30)) == 0.0


def test_extra_detections_keeps_only_new_objects():
    base = [(0, 0.9, (100, 100, 200, 300))]                 # person already found
    tiles = [
        (0, 0.8, (102, 101, 199, 298)),                     # same person -> dropped
        (0, 0.6, (700, 50, 712, 80)),                       # small far person -> new
        (0, 0.5, (701, 51, 713, 81)),                       # same from other tile -> dup
        (1, 0.7, (105, 100, 140, 130)),                     # helmet, other class -> new
    ]
    extras = extra_detections(base, tiles)
    assert [(c, s) for c, s, _ in extras] == [(1, 0.7), (0, 0.6)]


def test_merged_result_looks_like_yolo_result():
    class Base:
        boxes = []
    extra = ExtraBox(0, 0.6, (700, 50, 712, 80), track_id=1_000_000)
    r = MergedResult(Base(), [extra], {0: "person"})
    box = r.boxes[0]
    assert int(box.cls[0]) == 0 and float(box.conf[0]) == 0.6
    assert box.xyxy[0].tolist() == [700, 50, 712, 80]
    assert int(box.id[0]) == 1_000_000


def test_sahi_settings_default_off(monkeypatch):
    from engine import settings
    monkeypatch.setattr(settings, "get_settings", lambda: {"DETECTION": {"sahi": {"grid": 3}}})
    det = settings.get_detection_settings()
    assert det["sahi"]["enabled"] is False
    assert det["sahi"]["grid"] == 3 and det["sahi"]["confidence"] == 0.4
