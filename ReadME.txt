# Safety Dashboard – PPE & Industrial Safety System

## Overview
Safety Dashboard is a real-time AI-based industrial safety system that detects Personal Protective Equipment (PPE) violations using YOLO-based computer vision and a custom Safety Logic Engine.

The system analyzes live video streams, detects people and PPE items, and generates real-time safety alerts for industrial environments such as construction and factories.

---

## Key Features
- Real-time PPE detection (helmet, vest, gloves, mask, etc.)
- Person tracking across frames
- Safety Logic Engine (rule-based risk analysis)
- Live video stream analysis
- Alert generation (INFO / WARNING / CRITICAL)
- Dashboard for monitoring safety metrics
- Authentication system (JWT-based)
- Historical logs and analytics

---

## System Architecture
- **YOLO Real-Time Engine** → Object detection
- **Safety Logic Engine** → Risk evaluation & rules
- **Backend API (FastAPI-style layered architecture)**
- **Frontend Dashboard (React)**
- **Database layer (users, alerts, logs, stats)**

---

## Tech Stack
- Python
- YOLO (Ultralytics)
- OpenCV
- React
- FastAPI-style architecture
- JWT Authentication
- PostgreSQL (planned/optional)

---

## Safety Logic Engine
The core intelligence layer:

- Object combination (person + helmet, person + machine)
- PPE compliance checks
- Risk zone detection
- Rule-based alert system
- Severity classification (OK / WARNING / DANGER / CRITICAL)
- Tracking-based identity logic

---

## Backend Structure
- API layer (controllers)
- Application layer (services + validators)
- Domain layer (entities + interfaces)
- Infrastructure layer (DB + external AI client)
- Realtime pipeline (camera + processing)
- Engine module (AI + safety logic)

---

## Frontend Pages
- Login Page (JWT authentication)
- Live View (real-time video + alerts)
- Dashboard (analytics & KPIs)
- Logs (historical events)

---

## Dataset
- 21 datasets (pre-split structure: `pre_split1`)
- Multiple PPE classes
- YOLO formatted annotations

---

## How to Run

Backend (from `backend/`):
```bash
pip install -r requirements-ml.txt      # API + YOLO/OpenCV
cp .env.example .env                    # then set SECRET_KEY (and DATABASE_URL)
python create_user.py you@example.com "Your Name" admin
uvicorn main:app --reload
```

Frontend (from `frontend/`):
```bash
npm install
npm run dev
```

Tests (from `backend/`, no camera or GPU needed):
```bash
pip install -r requirements-dev.txt
python -m pytest
```

Docker (from `backend/`):
```bash
docker build -t safetyvision-backend .
docker run -p 8000:8000 --env-file .env safetyvision-backend
```

Detection, alert and distance thresholds are configured in
`backend/settings.json` (DETECTION, ALERTS, DISTANCES, PPE_PROFILES).
