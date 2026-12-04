# backend/domain/entities/daily_summary.py

# ------------------------------------------------------------
# DAILY SUMMARY (anonymous statistics, kept for good)
# Before the detailed per-person log is deleted (engine/retention.py)
# it is counted into these rows. No person numbers are stored here,
# only totals, so year-on-year trends survive the deletion (GDPR).
#
#   category "ppe":      item = "helmet" / "vest" / ...
#       count   = periods without that item
#       persons = people without it that day (sum of daily counts)
#       seconds = total time without it
#   category "ppe_any":  item = "all" -> people missing anything that day
#   category "incident": item = "<type>|<severity>"
# ------------------------------------------------------------

from sqlalchemy import Column, Float, Integer, String, UniqueConstraint

from infrastructure.persistence.db import Base


class DailySummary(Base):
    __tablename__ = "daily_summary"
    __table_args__ = (UniqueConstraint("date", "camera_id", "category", "item"),)

    id = Column(Integer, primary_key=True)
    date = Column(String, index=True)            # YYYY-MM-DD
    camera_id = Column(Integer, index=True, nullable=True)
    category = Column(String, index=True)
    item = Column(String)
    count = Column(Integer, default=0)
    persons = Column(Integer, default=0)
    seconds = Column(Float, default=0.0)
