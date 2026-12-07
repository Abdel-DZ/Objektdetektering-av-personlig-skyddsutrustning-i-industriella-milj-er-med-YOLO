# realtime/reid.py

# ------------------------------------------------------------
# PERSON RE-IDENTIFICATION (SAME DAY)
# DeepSORT keeps an id only while a person stays in view. When someone
# walks out and comes back, DeepSORT gives a new id -> a new alarm.
# This gallery remembers what each person looked like today (colour of
# head / upper body / legs) and gives a returning person their old id.
#
# - Ids are anonymous day numbers (1, 2, 3 ...), never names or faces.
# - Only appearance numbers are kept, no images.
# - Everything is cleared when the date changes: a new day starts fresh.
# ------------------------------------------------------------

from datetime import date

import numpy as np

STRIPES = 3        # head / upper body / legs
RG_BINS = 6        # chromaticity bins per axis
LIGHT_BINS = 4     # brightness bins

# Same place, moments later = the same person (the tracker lost them for
# a moment and started a new track): seen within NEAR_SECONDS and the box
# centre moved less than NEAR_DISTANCE x the person's height
NEAR_SECONDS = 2.0
NEAR_DISTANCE = 0.6
# ... unless they clearly look different (someone else stepped in)
NEAR_MIN_SIMILARITY = 0.75


def appearance_feature(crop):
    """
    Colour signature of a person crop (BGR uint8 array, any size).
    Per horizontal stripe: a 2D histogram of normalised colour (r, g)
    plus a brightness histogram. L2-normalised, so cosine = dot product.
    Uses only numpy (works without OpenCV).
    """
    crop = np.asarray(crop, dtype=np.float32)
    if crop.ndim != 3 or crop.shape[0] < STRIPES or crop.shape[1] < 2:
        return None
    # Ignore the outer 15 % left/right: mostly background
    w = crop.shape[1]
    crop = crop[:, int(w * 0.15): max(int(w * 0.85), int(w * 0.15) + 1)]

    parts = []
    for stripe in np.array_split(crop, STRIPES, axis=0):
        px = stripe.reshape(-1, 3)
        b, g, r = px[:, 0], px[:, 1], px[:, 2]
        s = b + g + r + 1e-6
        rg, _, _ = np.histogram2d(r / s, g / s, bins=RG_BINS, range=[[0, 1], [0, 1]])
        light, _ = np.histogram(s / 3, bins=LIGHT_BINS, range=(0, 256))
        parts.append(np.concatenate([rg.ravel(), light]) / max(len(px), 1))
    feat = np.sqrt(np.concatenate(parts))  # Hellinger: less dominated by big bins
    n = np.linalg.norm(feat)
    return feat / n if n > 0 else None


class PersonGallery:
    """
    Maps tracker ids (DeepSORT, short-lived) to day person ids (stable).

    assign(track_id, feature) -> day person id
      - known track          : same person id, appearance updated
      - new track at the same place as someone a moment ago
                             : that person's id (tracker lost them briefly)
      - new track, looks like someone seen earlier today
                             : that person's id (returning person)
      - otherwise            : a new person id
    A person id is never given to two boxes in the same picture: the
    caller passes `taken`, the ids already given out in this picture.
    """

    def __init__(self, match_threshold=0.95, min_gap_seconds=0.5, today_fn=date.today):
        self.match_threshold = match_threshold
        # A person can only "return" if they were out of view for a moment;
        # prevents two people standing side by side getting the same id
        self.min_gap_seconds = min_gap_seconds
        self.today_fn = today_fn
        self._reset()

    def _reset(self):
        self.day = self.today_fn()
        self.next_id = 1
        self.features = {}     # person id -> mean appearance
        self.last_seen = {}    # person id -> timestamp
        self.last_box = {}     # person id -> (x1, y1, x2, y2) when last seen
        self.track_to_person = {}

    def _check_day(self):
        if self.today_fn() != self.day:
            self._reset()

    def known(self, track_id):
        return track_id in self.track_to_person

    def assign(self, track_id, feature, now, box=None, taken=None):
        self._check_day()

        pid = self.track_to_person.get(track_id)
        if pid is None:
            pid = self._match(feature, now, box, taken)
            if pid is None:
                pid = self.next_id
                self.next_id += 1
            self.track_to_person[track_id] = pid

        self.last_seen[pid] = now
        if box is not None:
            self.last_box[pid] = tuple(box)
        if feature is not None:
            old = self.features.get(pid)
            # Slow moving average: one odd frame does not change who you are
            mixed = feature if old is None else 0.9 * old + 0.1 * feature
            self.features[pid] = mixed / np.linalg.norm(mixed)
        return pid

    def _match(self, feature, now, box=None, taken=None):
        if taken is None:
            # Caller does not know what else is in the picture: anyone seen
            # very recently is assumed to still be in view
            taken = {p for p, t in self.last_seen.items() if now - t < self.min_gap_seconds}

        # 1. Same place, a moment later
        if box is not None:
            best, best_d = None, NEAR_DISTANCE
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            for pid, old in self.last_box.items():
                if pid in taken or now - self.last_seen.get(pid, -1e9) > NEAR_SECONDS:
                    continue
                old_f = self.features.get(pid)
                if (feature is not None and old_f is not None
                        and float(np.dot(old_f, feature)) < NEAR_MIN_SIMILARITY):
                    continue
                ox, oy = (old[0] + old[2]) / 2, (old[1] + old[3]) / 2
                height = max(old[3] - old[1], box[3] - box[1], 1)
                d = ((cx - ox) ** 2 + (cy - oy) ** 2) ** 0.5 / height
                if d < best_d:
                    best, best_d = pid, d
            if best is not None:
                return best

        # 2. Looks the same as someone seen earlier today
        if feature is None:
            return None
        best, best_sim = None, self.match_threshold
        for pid, f in self.features.items():
            if pid in taken:
                continue
            sim = float(np.dot(f, feature))
            if sim >= best_sim:
                best, best_sim = pid, sim
        return best
