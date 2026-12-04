# engine/retention.py

# ------------------------------------------------------------
# DATA RETENTION (GDPR) + LONG-TERM STATISTICS
#
# The detailed log ("Person 7 without helmet 07:42-09:15") can point to
# a real worker, so it is personal data and is kept only
# PRIVACY.retention_days (default 90, set in the app).
#
# Every night, days older than that are first counted into the
# anonymous daily_summary table (no person numbers) and then deleted
# from person_compliance and incidents. Trends over months and years
# (trend()) read the summary plus the detailed rows that are still here.
# Frame counts (stats_daily, camera_stats_daily) are anonymous already.
# ------------------------------------------------------------

import logging
import threading
from collections import defaultdict
from datetime import date, datetime, timedelta

from domain.entities.daily_summary import DailySummary
from domain.entities.incident import Incident
from domain.entities.person_compliance import PersonCompliance
from domain.entities.stats_daily import CameraStatsDaily, StatsDaily

logger = logging.getLogger(__name__)

DEFAULT_RETENTION_DAYS = 90
MIN_RETENTION_DAYS = 7
MAX_RETENTION_DAYS = 3650
CHECK_EVERY_SECONDS = 3600

_stop = threading.Event()
last_run = None       # {"at", "days", "periods", "incidents"} of the last clean-up
last_error = None


def retention_days():
    from engine.settings import get_settings
    try:
        days = int(get_settings().get("PRIVACY", {}).get("retention_days",
                                                         DEFAULT_RETENTION_DAYS))
    except (TypeError, ValueError):
        days = DEFAULT_RETENTION_DAYS
    return min(MAX_RETENTION_DAYS, max(MIN_RETENTION_DAYS, days))


# ------------------------------------------------------------
# COUNTING
# ------------------------------------------------------------
def _new_bucket():
    return {"count": 0, "persons": set(), "seconds": 0.0}


def aggregate(db, day_from, day_to, camera_id=None):
    """Totals of the detailed rows from day_from to day_to (YYYY-MM-DD, both
    included): {(date, camera_id, category, item): {count, persons(set), seconds}}"""
    out = defaultdict(_new_bucket)

    q = db.query(PersonCompliance).filter(PersonCompliance.day >= day_from,
                                          PersonCompliance.day <= day_to)
    if camera_id is not None:
        q = q.filter(PersonCompliance.camera_id == camera_id)
    for r in q:
        seconds = (r.ended_at - r.started_at).total_seconds() if r.ended_at and r.started_at else 0.0
        # People missing anything at all (one person missing two items counts once)
        any_b = out[(r.day, r.camera_id, "ppe_any", "all")]
        any_b["count"] += 1
        any_b["persons"].add(r.person_id)
        any_b["seconds"] += max(0.0, seconds)
        for item in [m for m in (r.missing or "").split(",") if m]:
            b = out[(r.day, r.camera_id, "ppe", item)]
            b["count"] += 1
            b["persons"].add(r.person_id)
            b["seconds"] += max(0.0, seconds)

    start = datetime.fromisoformat(day_from)
    end = datetime.fromisoformat(day_to) + timedelta(days=1)
    q = db.query(Incident).filter(Incident.started_at >= start, Incident.started_at < end)
    if camera_id is not None:
        q = q.filter(Incident.camera_id == camera_id)
    for r in q:
        b = out[(r.started_at.date().isoformat(), r.camera_id, "incident",
                 f"{r.type}|{r.severity}")]
        b["count"] += 1
        b["persons"].add(r.person_id)
        b["seconds"] += float(r.duration_seconds or 0.0)
    return out


def _old_days(db, cutoff):
    days = {d for (d,) in db.query(PersonCompliance.day)
            .filter(PersonCompliance.day < cutoff).distinct()}
    first = datetime.fromisoformat(cutoff)
    days |= {r.started_at.date().isoformat() for r in
             db.query(Incident.started_at).filter(Incident.started_at < first)}
    return sorted(days)


def summarize_and_delete(db, today=None):
    """Count every day older than the retention time into daily_summary,
    then delete its detailed rows. One transaction per day."""
    global last_run
    today = today or date.today()
    cutoff = (today - timedelta(days=retention_days())).isoformat()
    result = {"at": datetime.now().isoformat(timespec="seconds"), "cutoff": cutoff,
              "days": 0, "periods": 0, "incidents": 0}
    for day in _old_days(db, cutoff):
        try:
            for (d, cam, cat, item), b in aggregate(db, day, day).items():
                row = (db.query(DailySummary)
                       .filter(DailySummary.date == d, DailySummary.camera_id == cam,
                               DailySummary.category == cat, DailySummary.item == item)
                       .first())
                if row is None:
                    row = DailySummary(date=d, camera_id=cam, category=cat, item=item,
                                       count=0, persons=0, seconds=0.0)
                    db.add(row)
                row.count = (row.count or 0) + b["count"]
                row.persons = (row.persons or 0) + len(b["persons"])
                row.seconds = (row.seconds or 0.0) + b["seconds"]
            start = datetime.fromisoformat(day)
            result["periods"] += (db.query(PersonCompliance)
                                  .filter(PersonCompliance.day == day)
                                  .delete(synchronize_session=False))
            result["incidents"] += (db.query(Incident)
                                    .filter(Incident.started_at >= start,
                                            Incident.started_at < start + timedelta(days=1))
                                    .delete(synchronize_session=False))
            db.commit()
            result["days"] += 1
        except Exception:
            db.rollback()
            raise
    last_run = result
    if result["days"]:
        logger.info(f"Retention: {result['days']} day(s) summarised, "
                    f"{result['periods']} periods and {result['incidents']} incidents deleted")
    return result


# ------------------------------------------------------------
# TRENDS (months / years)
# ------------------------------------------------------------
def _month(d):
    return d[:7]


def _months_back(today, months):
    y, m = today.year, today.month - (months - 1)
    while m <= 0:
        m += 12
        y -= 1
    return date(y, m, 1)


def trend(db, months=12, camera_id=None, today=None):
    """One row per month: people / periods without PPE (per item),
    incidents and the share of frames where everyone wore their PPE."""
    today = today or date.today()
    first = _months_back(today, months)
    day_from, day_to = first.isoformat(), today.isoformat()

    rows = {}
    m = first
    while m <= today:
        key = m.strftime("%Y-%m")
        rows[key] = {"month": key, "persons_without_ppe": 0, "periods": 0, "by_item": {},
                     "incidents": 0, "frames": 0, "compliant_frames": 0}
        m = date(m.year + (m.month == 12), m.month % 12 + 1, 1)

    def add(d, cat, item, count, persons):
        r = rows.get(_month(d))
        if r is None:
            return
        if cat == "ppe_any":
            r["persons_without_ppe"] += persons
        elif cat == "ppe":
            r["periods"] += count
            r["by_item"][item] = r["by_item"].get(item, 0) + persons
        else:
            r["incidents"] += count

    # Old days (already summarised) ...
    q = db.query(DailySummary).filter(DailySummary.date >= day_from, DailySummary.date <= day_to)
    if camera_id is not None:
        q = q.filter(DailySummary.camera_id == camera_id)
    for s in q:
        add(s.date, s.category, s.item, s.count or 0, s.persons or 0)
    # ... plus the days still in the detailed log
    for (d, _cam, cat, item), b in aggregate(db, day_from, day_to, camera_id).items():
        add(d, cat, item, b["count"], len(b["persons"]))

    # Frames (anonymous, never deleted)
    if camera_id is None:
        frames = db.query(StatsDaily).filter(StatsDaily.date >= day_from, StatsDaily.date <= day_to)
    else:
        frames = db.query(CameraStatsDaily).filter(CameraStatsDaily.date >= day_from,
                                                   CameraStatsDaily.date <= day_to,
                                                   CameraStatsDaily.camera_id == camera_id)
    for f in frames:
        r = rows.get(_month(f.date))
        if r is not None:
            r["frames"] += f.total_frames or 0
            r["compliant_frames"] += f.compliant_frames or 0

    out = []
    for r in rows.values():
        r["compliance_pct"] = (round(100 * r["compliant_frames"] / r["frames"], 1)
                               if r["frames"] else None)    # None = no camera ran
        out.append(r)
    return out


# ------------------------------------------------------------
# NIGHTLY JOB
# ------------------------------------------------------------
def _loop():
    global last_error
    done_day = None
    while not _stop.is_set():
        if done_day != date.today():
            from infrastructure.persistence.db import SessionLocal
            db = SessionLocal()
            try:
                summarize_and_delete(db)
                last_error = None
                done_day = date.today()
            except Exception as e:
                last_error = str(e)
                logger.error(f"Retention clean-up failed: {e}")
            finally:
                db.close()
        _stop.wait(CHECK_EVERY_SECONDS)


def start_retention():
    _stop.clear()
    threading.Thread(target=_loop, name="retention", daemon=True).start()


def stop_retention():
    _stop.set()
