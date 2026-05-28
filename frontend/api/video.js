// app/api/video.js
// ------------------------------------------------------------
// VIDEO STREAM + YOLO DETECTIONS API WRAPPERS
// Handles WebSocket camera stream and metadata fetch.
// ------------------------------------------------------------

const API_URL = "http://localhost:8000";

// ------------------------------------------------------------
// Connect to backend WebSocket for live camera frames
// ------------------------------------------------------------
export function connectVideoStream(token) {

 // Connect to backend WebSocket for live camera frames
  const wsUrl = `${API_URL.replace("http", "ws")}/video/stream?token=${token}`;
  return new WebSocket(wsUrl);
}

// ------------------------------------------------------------
// Fetch YOLO detection metadata (boxes, classes, risk)
// ------------------------------------------------------------
export async function getDetections(token) {

  // Fetch YOLO detection metadata (boxes, classes, risk)
  const res = await fetch(`${API_URL}/video/detections`, {
    headers: { Authorization: `Bearer ${token}` }
  });

  if (!res.ok) throw new Error("Failed to fetch detections");
  return res.json();
}
