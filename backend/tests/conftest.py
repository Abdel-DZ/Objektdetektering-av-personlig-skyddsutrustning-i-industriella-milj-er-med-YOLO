# Test setup: temporary database and stubbed computer-vision packages,
# so the tests run without a camera, a GPU, OpenCV or YOLO installed.

import os
import sys
import tempfile
from unittest.mock import MagicMock

_db_file = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_db_file}"
os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ["PPE_START_CAMERAS"] = "0"   # no camera workers in tests

for name in ["cv2", "ultralytics", "deep_sort_realtime",
             "deep_sort_realtime.deepsort_tracker"]:
    sys.modules.setdefault(name, MagicMock())

import numpy as np
import pytest


def make_obj(obj_id, cls, x1, y1, x2, y2):
    return {
        "id": obj_id,
        "class": cls,
        "bbox": np.array([x1, y1, x2, y2], dtype=float),
        "center": np.array([(x1 + x2) / 2, (y1 + y2) / 2], dtype=float),
    }


@pytest.fixture
def obj():
    return make_obj
