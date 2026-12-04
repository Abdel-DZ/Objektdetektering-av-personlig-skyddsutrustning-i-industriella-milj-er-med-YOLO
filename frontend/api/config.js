// frontend/api/config.js

// ------------------------------------------------------------
// BACKEND ADDRESS — one place for every API call and the WebSocket.
// Override with VITE_API_URL (e.g. in frontend/.env.local).
// ------------------------------------------------------------

export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
export const WS_URL = API_URL.replace(/^http/, "ws");
