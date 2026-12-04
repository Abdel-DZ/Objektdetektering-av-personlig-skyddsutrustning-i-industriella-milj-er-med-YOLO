# engine/ai_review.py

# ------------------------------------------------------------
# AI REVIEW OF PPE ALARMS (CLAUDE)
# YOLO runs on every frame for free; Claude looks at ONE crop of the
# person when a new PPE period starts and says whether the alarm is
# right ("cap, not a helmet" -> rejected). Cost depends on the number
# of new alarms, not on the frame rate.
#
# - Runs in a background thread: the camera never waits for Claude.
# - Hourly cap (max_per_hour): above it, alarms stay unreviewed.
# - Without an API key (ANTHROPIC_API_KEY, e.g. in backend/.env) or when
#   disabled, nothing is sent and alarms work as before.
# - Only a crop of the person is sent, never the whole frame.
# ------------------------------------------------------------

import base64
import logging
import os
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from typing import List, Literal

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "claude-haiku-5-5"

SYSTEM_PROMPT = (
    "You check alarms from a camera system on construction sites and in "
    "factories. An object detector believes a worker is missing required "
    "personal protective equipment (PPE). You get a crop of that one person. "
    "Decide whether the detector is right.\n"
    "- confirmed: the listed item(s) are really missing.\n"
    "- rejected: the person IS wearing the item (e.g. a real hard hat, a "
    "high-visibility vest), so the alarm is false.\n"
    "- unsure: the image is too small, blurry or cut off to tell.\n"
    "A cap, beanie or hood is not a hard hat. Ordinary glasses are not "
    "safety goggles. A normal jacket is not a high-visibility vest. "
    "Write the reason in Swedish, one short sentence."
)


class Review(BaseModel):
    verdict: Literal["confirmed", "rejected", "unsure"]
    missing: List[str] = Field(description="Items really missing, from the list asked about")
    reason: str = Field(description="One short sentence in Swedish")


class HourlyLimit:
    """At most `max_per_hour` calls in any rolling hour."""

    def __init__(self, max_per_hour, clock=time.time):
        self.max_per_hour = int(max_per_hour)
        self.clock = clock
        self.calls = deque()

    def allow(self) -> bool:
        now = self.clock()
        while self.calls and now - self.calls[0] >= 3600:
            self.calls.popleft()
        if len(self.calls) >= self.max_per_hour:
            return False
        self.calls.append(now)
        return True

    def used(self) -> int:
        now = self.clock()
        return sum(1 for t in self.calls if now - t < 3600)


def crop_person(frame, box, margin=0.1, max_side=512):
    """JPEG bytes of the person box (x, y, w, h) with a small margin."""
    import cv2
    h, w = frame.shape[:2]
    x, y, bw, bh = box
    mx, my = bw * margin, bh * margin
    x1, y1 = max(0, int(x - mx)), max(0, int(y - my))
    x2, y2 = min(w, int(x + bw + mx)), min(h, int(y + bh + my))
    crop = frame[y1:y2, x1:x2]
    if crop.size == 0:
        return None
    scale = max_side / max(crop.shape[:2])
    if scale < 1:
        crop = cv2.resize(crop, (int(crop.shape[1] * scale), int(crop.shape[0] * scale)))
    ok, buf = cv2.imencode(".jpg", crop, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return buf.tobytes() if ok else None


def ask_claude(client, model, jpeg, missing):
    """One review call. Returns {"verdict", "missing", "reason"}."""
    response = client.messages.parse(
        model=model,
        max_tokens=1024,  # room for (low-effort) thinking plus the short JSON
        output_config={"effort": "low"},
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {
                    "type": "base64", "media_type": "image/jpeg",
                    "data": base64.standard_b64encode(jpeg).decode("ascii")}},
                {"type": "text", "text": "The detector says this person is missing: "
                                         + ", ".join(missing) + ". Is that right?"},
            ],
        }],
        output_format=Review,
    )
    if response.stop_reason == "refusal" or response.parsed_output is None:
        return {"verdict": "unsure", "missing": list(missing),
                "reason": "AI kunde inte bedöma bilden."}
    r = response.parsed_output
    return {"verdict": r.verdict, "missing": r.missing, "reason": r.reason}


def _error_text(e) -> str:
    """Short Swedish message for the settings panel."""
    try:
        import anthropic
    except ImportError:
        return "Paketet anthropic saknas (pip install anthropic)"
    if isinstance(e, anthropic.AuthenticationError):
        return "Ogiltig API-nyckel"
    if isinstance(e, anthropic.RateLimitError):
        return "Claude: för många anrop just nu"
    if isinstance(e, anthropic.APIConnectionError):
        return "Ingen kontakt med Claude"
    if isinstance(e, anthropic.APIStatusError):
        return f"Claude-fel {e.status_code}"
    return "AI-granskningen misslyckades"


class AlarmReviewer:
    """
    submit(key, jpeg, missing) queues a review in the background.
    drain() returns finished reviews: [{"key", "verdict", "missing", "reason"}].
    """

    def __init__(self, enabled=False, model=DEFAULT_MODEL, max_per_hour=200,
                 client_factory=None, ask=ask_claude):
        self.enabled = enabled
        self.model = model
        self.limit = HourlyLimit(max_per_hour)
        self.client_factory = client_factory or self._default_client
        self.ask = ask
        self._client = None
        self._done = []
        self._lock = threading.Lock()
        self._pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="ai-review")
        self.last_error = None

    @staticmethod
    def key_present() -> bool:
        return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))

    @staticmethod
    def _default_client():
        import anthropic
        return anthropic.Anthropic(timeout=30.0)

    def configure(self, enabled, model, max_per_hour):
        self.enabled = bool(enabled)
        self.model = model or DEFAULT_MODEL
        self.limit.max_per_hour = int(max_per_hour)

    def status(self) -> str:
        if not self.enabled:
            return "off"
        if not self.key_present():
            return "no_key"
        return "on"

    def submit(self, key, jpeg, missing) -> str:
        """Returns "queued", or why nothing was sent."""
        if self.status() != "on":
            return self.status()
        if jpeg is None:
            return "no_image"
        if not self.limit.allow():
            return "limit"
        self._pool.submit(self._run, key, jpeg, list(missing))
        return "queued"

    def _run(self, key, jpeg, missing):
        try:
            if self._client is None:
                self._client = self.client_factory()
            result = self.ask(self._client, self.model, jpeg, missing)
            self.last_error = None
        except Exception as e:  # never let a review break the live stream
            self.last_error = _error_text(e)
            logger.error(f"AI review failed: {e}")
            result = {"verdict": "error", "missing": missing, "reason": self.last_error}
        with self._lock:
            self._done.append({"key": key, **result})

    def drain(self):
        with self._lock:
            done, self._done = self._done, []
        return done
