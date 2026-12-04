# backend/domain/entities/camera.py

# ------------------------------------------------------------
# CAMERA
# One row per camera the system watches. Each enabled camera runs in
# its own background worker (engine/camera_worker.py).
#   source: "0" = first USB camera, "rtsp://..." / "http://..." = IP
#           camera, anything else = path to a video file (testing)
# ------------------------------------------------------------

from sqlalchemy import Boolean, Column, Integer, String

from infrastructure.persistence.db import Base


class Camera(Base):
    __tablename__ = "cameras"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    source = Column(String, nullable=False)
    enabled = Column(Boolean, default=True)
    # Per-camera settings; None = follow the global setting
    ppe_profile = Column(String, nullable=True)   # key in settings.json PPE_PROFILES
    sahi = Column(String, nullable=True)          # "on" | "off" | None
