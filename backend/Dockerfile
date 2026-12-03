# Backend image (API + YOLO). Build from the backend/ folder:
#   docker build -t safetyvision-backend .
#   docker run -p 8000:8000 --env-file .env safetyvision-backend
# Live camera inside Docker needs the device passed through, e.g.
#   --device /dev/video0   (Linux)  or set DETECTION.camera_source to an RTSP URL.
FROM python:3.11-slim

# Shared libraries needed by OpenCV
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt requirements-ml.txt ./
RUN pip install --no-cache-dir -r requirements-ml.txt

COPY . .

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
