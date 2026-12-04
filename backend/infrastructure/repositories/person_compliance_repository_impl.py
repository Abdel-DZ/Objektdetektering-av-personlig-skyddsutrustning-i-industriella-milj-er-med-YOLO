# backend/infrastructure/repositories/person_compliance_repository_impl.py

# ------------------------------------------------------------
# PERSON COMPLIANCE REPOSITORY
# Stores the periods produced by engine/person_log.py.
# ------------------------------------------------------------

from typing import List

from sqlalchemy.orm import Session

from domain.entities.person_compliance import PersonCompliance


class PersonComplianceRepository:
    def __init__(self, db: Session):
        self.db = db

    def open(self, period) -> int:
        row = PersonCompliance(
            day=period["day"],
            person_id=period["person_id"],
            camera_id=period.get("camera_id"),
            missing=",".join(period["missing"]),
            started_at=period["started_at"],
        )
        self.db.add(row)
        self.db.commit()
        return row.id

    def close(self, record_id, ended_at, ended_by, missing) -> None:
        row = self.db.get(PersonCompliance, record_id)
        if row is None:
            return
        row.ended_at = ended_at
        row.ended_by = ended_by
        row.missing = ",".join(missing)
        self.db.commit()

    def set_ai_result(self, record_id, verdict, reason) -> None:
        row = self.db.get(PersonCompliance, record_id)
        if row is None:
            return
        row.ai_verdict = verdict
        row.ai_reason = reason
        self.db.commit()

    def set_notified(self, record_id, status, detail, when) -> None:
        row = self.db.get(PersonCompliance, record_id)
        if row is None:
            return
        row.notify_status = status
        row.notify_detail = detail
        row.notified_at = when
        self.db.commit()

    def close_all_open(self, ended_by="restart", camera_id=None) -> int:
        """
        Periods left open by a backend restart cannot be continued (the
        re-identification memory is gone). Their end time is unknown, so
        ended_at stays empty and ended_by says why. camera_id: only that
        camera (its worker was restarted); None = all cameras.
        """
        q = self.db.query(PersonCompliance).filter(PersonCompliance.ended_by.is_(None))
        if camera_id is not None:
            q = q.filter(PersonCompliance.camera_id == camera_id)
        rows = q.all()
        for row in rows:
            row.ended_by = ended_by
        self.db.commit()
        return len(rows)

    def max_person_id(self, day: str, camera_id=None) -> int:
        """Highest person id used today (on that camera), so a restart
        continues numbering."""
        q = self.db.query(PersonCompliance.person_id).filter(PersonCompliance.day == day)
        if camera_id is not None:
            q = q.filter(PersonCompliance.camera_id == camera_id)
        row = (
            q
            .order_by(PersonCompliance.person_id.desc())
            .first()
        )
        return int(row[0]) if row else 0

    def get_day(self, day: str) -> List[PersonCompliance]:
        return (
            self.db.query(PersonCompliance)
            .filter(PersonCompliance.day == day)
            .order_by(PersonCompliance.camera_id, PersonCompliance.person_id,
                      PersonCompliance.started_at)
            .all()
        )
