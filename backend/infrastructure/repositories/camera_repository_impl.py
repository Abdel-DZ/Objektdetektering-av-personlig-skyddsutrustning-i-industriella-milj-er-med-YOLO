# backend/infrastructure/repositories/camera_repository_impl.py

# ------------------------------------------------------------
# CAMERA REPOSITORY
# ------------------------------------------------------------

from typing import List, Optional

from sqlalchemy.orm import Session

from domain.entities.camera import Camera


class CameraRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self) -> List[Camera]:
        return self.db.query(Camera).order_by(Camera.id).all()

    def get(self, camera_id: int) -> Optional[Camera]:
        return self.db.get(Camera, camera_id)

    def create(self, name: str, source: str, enabled: bool = True) -> Camera:
        row = Camera(name=name, source=source, enabled=enabled)
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def update(self, camera_id: int, changes: dict) -> Optional[Camera]:
        row = self.get(camera_id)
        if row is None:
            return None
        for key in ("name", "source", "enabled"):
            if changes.get(key) is not None:
                setattr(row, key, changes[key])
        for key in ("ppe_profile", "sahi"):   # None here = back to the global setting
            if key in changes:
                setattr(row, key, changes[key])
        self.db.commit()
        self.db.refresh(row)
        return row

    def delete(self, camera_id: int) -> bool:
        row = self.get(camera_id)
        if row is None:
            return False
        self.db.delete(row)
        self.db.commit()
        return True

    def ensure_default(self, source) -> None:
        """First start: create "Kamera 1" from settings.json camera_source."""
        if self.db.query(Camera).count() == 0:
            self.create("Kamera 1", str(source))
