// app/api/alerts.js
// ------------------------------------------------------------
// ALERTS API WRAPPERS
// Fetch recent alerts and full alert history.
// ------------------------------------------------------------

const API_URL = "http://localhost:8000";

// ------------------------------------------------------------
// Fetch last 20 alerts (for LiveView)
// ------------------------------------------------------------
export async function getRecentAlerts(token) {

  // Fetch a single user by ID
  const res = await fetch(`${API_URL}/alerts/recent`, {
    headers: { Authorization: `Bearer ${token}` }
  });

  if (!res.ok) throw new Error("Failed to fetch recent alerts");
  return res.json();
}

// ------------------------------------------------------------
// Fetch full alert history (for Logs page)
// ------------------------------------------------------------
export async function getAllAlerts(token) {

  // Fetch full alert history for Logs page
  const res = await fetch(`${API_URL}/alerts/all`, {
    headers: { Authorization: `Bearer ${token}` }
  });

  if (!res.ok) throw new Error("Failed to fetch all alerts");
  return res.json();
}
