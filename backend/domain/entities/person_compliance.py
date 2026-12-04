# backend/domain/entities/person_compliance.py

# ------------------------------------------------------------
# PERSON COMPLIANCE PERIOD
# One row per period a person was without required PPE on one day:
#   day 2026-12-04, person 7, missing "helmet", 07:42 -> 09:15
# Person ids are anonymous day numbers (they restart every day).
# ------------------------------------------------------------

from sqlalchemy import Column, DateTime, Integer, String

from infrastructure.persistence.db import Base


class PersonCompliance(Base):
    __tablename__ = "person_compliance"

    id = Column(Integer, primary_key=True, index=True)

    # Local date (YYYY-MM-DD) and the person's id on that day
    day = Column(String, index=True)
    person_id = Column(Integer, index=True)
    # Camera the person was seen on (person numbers are per camera)
    camera_id = Column(Integer, index=True, nullable=True)

    # Comma separated missing items, e.g. "helmet,vest"
    missing = Column(String)

    # Local time; ended_at is empty while the period is still open
    started_at = Column(DateTime)
    ended_at = Column(DateTime, nullable=True)

    # "compliant" (seen wearing everything) or "day_end"
    ended_by = Column(String, nullable=True)

    # AI review (engine/ai_review.py): confirmed / rejected / unsure /
    # error; empty = not reviewed (AI off, no key, or hourly cap reached)
    ai_verdict = Column(String, nullable=True)
    ai_reason = Column(String, nullable=True)

    # Notification (engine/notify.py): "sent" / "failed"; empty = none sent
    notify_status = Column(String, nullable=True)
    notify_detail = Column(String, nullable=True)   # e.g. "email ok, teams fel"
    notified_at = Column(DateTime, nullable=True)
