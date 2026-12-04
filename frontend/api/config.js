// frontend/api/config.js

// ------------------------------------------------------------
// BACKEND ADDRESS — one place for every API call and the WebSocket.
// Override with VITE_API_URL (e.g. in frontend/.env.local).
// The installed version (npm run build) is served by the backend
// itself, so it talks to the address it was opened from (http or https).
// ------------------------------------------------------------

export const API_URL =
  import.meta.env.VITE_API_URL ||
  (import.meta.env.PROD ? window.location.origin : "http://localhost:8000");
export const WS_URL = API_URL.replace(/^http/, "ws");
