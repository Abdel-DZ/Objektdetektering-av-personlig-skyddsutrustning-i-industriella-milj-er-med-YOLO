# engine/notify.py

# ------------------------------------------------------------
# ALARM NOTIFICATIONS (E-MAIL + MICROSOFT TEAMS)
# One message per PPE period, never per frame.
#
# Who gets notified is decided by should_notify():
#   AI confirmed           -> always
#   AI rejected            -> never (false alarm)
#   not reviewed / unsure  -> only if "only AI-confirmed" is off
#
# - E-mail: SMTP server from backend/.env (SMTP_HOST, SMTP_PORT,
#   SMTP_USER, SMTP_PASSWORD, SMTP_FROM, SMTP_STARTTLS). Recipients and
#   the Teams webhook are set in the app and stored in the database.
# - Sending runs in a background thread: the camera never waits.
# - Text only: no image of the person leaves the system.
# ------------------------------------------------------------

import json
import logging
import os
import smtplib
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from email.message import EmailMessage

from engine.ai_review import HourlyLimit

logger = logging.getLogger(__name__)

VERDICT_TEXT = {
    "confirmed": "Bekräftat av AI",
    "unsure": "AI osäker",
    "error": "AI-kontroll misslyckades",
    None: "Ej AI-kontrollerat",
}


PPE_SV = {"helmet": "hjälm", "vest": "väst", "gloves": "handskar",
          "safety_shoes": "skyddsskor", "goggles": "skyddsglasögon", "mask": "mask"}


def should_notify(verdict, only_confirmed) -> bool:
    if verdict == "confirmed":
        return True
    if verdict == "rejected":
        return False
    return not only_confirmed


def smtp_configured() -> bool:
    return bool(os.environ.get("SMTP_HOST"))


def build_message(alarm):
    """alarm: {"person_id", "missing": [...], "started_at": datetime, "ai_verdict", "ai_reason"}"""
    missing = ", ".join(PPE_SV.get(m, m.replace("_", " ")) for m in alarm["missing"])
    since = alarm["started_at"].strftime("%H:%M")
    where = f"{alarm['camera_name']}: " if alarm.get("camera_name") else ""
    subject = f"PPE-larm: {where}Person {alarm['person_id']} saknar {missing}"
    lines = [
        f"{where}Person {alarm['person_id']} saknar {missing} sedan {since} "
        f"({alarm['started_at'].strftime('%Y-%m-%d')}).",
        f"{VERDICT_TEXT.get(alarm.get('ai_verdict'), alarm.get('ai_verdict'))}"
        + (f": {alarm['ai_reason']}" if alarm.get("ai_reason") else ""),
    ]
    if alarm.get("test"):
        subject = "Testmeddelande från SafetyVision"
        lines = ["Det här är ett test. Aviseringar för PPE-larm fungerar."]
    return subject, "\n".join(lines)


def send_email(recipients, subject, body, timeout=15):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = os.environ.get("SMTP_FROM") or os.environ.get("SMTP_USER") or "safetyvision@localhost"
    msg["To"] = ", ".join(recipients)
    msg.set_content(body)
    host = os.environ["SMTP_HOST"]
    port = int(os.environ.get("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port, timeout=timeout) as s:
        if os.environ.get("SMTP_STARTTLS", "true").lower() not in ("0", "false", "no"):
            s.starttls()
        if os.environ.get("SMTP_USER"):
            s.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASSWORD", ""))
        s.send_message(msg)


def send_teams(webhook_url, subject, body, timeout=15):
    """Adaptive card: works with Teams Workflows webhooks."""
    card = {
        "type": "message",
        "attachments": [{
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": {
                "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                "type": "AdaptiveCard",
                "version": "1.4",
                "body": [
                    {"type": "TextBlock", "text": subject, "weight": "Bolder",
                     "size": "Medium", "color": "Attention", "wrap": True},
                    {"type": "TextBlock", "text": body, "wrap": True},
                ],
            },
        }],
    }
    req = urllib.request.Request(
        webhook_url, data=json.dumps(card).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        if r.status >= 300:
            raise RuntimeError(f"Teams svarade {r.status}")


def _short_error(e) -> str:
    if isinstance(e, smtplib.SMTPAuthenticationError):
        return "fel SMTP-användare/lösenord"
    if isinstance(e, (smtplib.SMTPException, OSError)) and not str(e):
        return type(e).__name__
    return str(e)[:120] or type(e).__name__


class Notifier:
    """
    configure(cfg) with the settings stored in the database.
    submit(key, alarm) queues one message; drain() returns
    [{"key", "status": "sent" | "failed", "detail"}].
    """

    def __init__(self, send_email_fn=send_email, send_teams_fn=send_teams):
        self.cfg = {"enabled": False, "only_confirmed": True, "email_enabled": False,
                    "email_to": [], "teams_enabled": False, "teams_webhook_url": "",
                    "max_per_hour": 30}
        self.limit = HourlyLimit(30)
        self.send_email_fn = send_email_fn
        self.send_teams_fn = send_teams_fn
        self._done = []
        self._lock = threading.Lock()
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="notify")
        self.last_error = None

    def configure(self, cfg):
        self.cfg = dict(cfg)
        self.limit.max_per_hour = int(cfg.get("max_per_hour") or 30)

    def channels(self):
        c = self.cfg
        out = []
        if c.get("email_enabled") and c.get("email_to") and smtp_configured():
            out.append("email")
        if c.get("teams_enabled") and c.get("teams_webhook_url"):
            out.append("teams")
        return out

    def wants(self, verdict) -> bool:
        return bool(self.cfg.get("enabled")) and bool(self.channels()) and \
            should_notify(verdict, self.cfg.get("only_confirmed", True))

    def submit(self, key, alarm) -> str:
        if not self.wants(alarm.get("ai_verdict")):
            return "skipped"
        if not self.limit.allow():
            return "limit"
        self._pool.submit(self._run, key, alarm)
        return "queued"

    def send_now(self, alarm):
        """Send on every active channel; returns {"email": "ok"|error, ...}."""
        subject, body = build_message(alarm)
        result = {}
        for ch in self.channels():
            try:
                if ch == "email":
                    self.send_email_fn(self.cfg["email_to"], subject, body)
                else:
                    self.send_teams_fn(self.cfg["teams_webhook_url"], subject, body)
                result[ch] = "ok"
            except Exception as e:
                logger.error(f"Notification via {ch} failed: {e}")
                result[ch] = _short_error(e)
        return result

    def _run(self, key, alarm):
        try:
            result = self.send_now(alarm)
        except Exception as e:  # never break the live stream
            result = {"all": _short_error(e)}
        failed = {k: v for k, v in result.items() if v != "ok"}
        self.last_error = "; ".join(f"{k}: {v}" for k, v in failed.items()) or None
        status = "sent" if result and len(failed) < len(result) else "failed"
        detail = ", ".join(f"{k} {'ok' if v == 'ok' else 'fel'}" for k, v in result.items())
        with self._lock:
            self._done.append({"key": key, "status": status, "detail": detail})

    def drain(self):
        with self._lock:
            done, self._done = self._done, []
        return done
