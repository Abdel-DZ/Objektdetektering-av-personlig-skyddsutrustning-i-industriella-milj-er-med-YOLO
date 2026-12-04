// frontend/api/notifications.js

// ------------------------------------------------------------
// ALARM NOTIFICATION API WRAPPERS (admin / manager only)
// E-mail and Microsoft Teams, once per PPE period.
// ------------------------------------------------------------

import { API_URL } from "./config";

async function errorText(res, fallback) {
  try {
    const body = await res.json();
    if (Array.isArray(body.detail)) return body.detail.map((d) => d.msg).join("; ");
    return body.detail || body.error || fallback;
  } catch {
    return fallback;
  }
}

// Returns null for users who may not see the settings (403)
export async function getNotificationSettings(token) {
  const res = await fetch(`${API_URL}/notifications/settings`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (res.status === 403) return null;
  if (!res.ok) throw new Error(await errorText(res, "Kunde inte hämta aviseringar"));
  return res.json();
}

export async function saveNotificationSettings(token, changes) {
  const res = await fetch(`${API_URL}/notifications/settings`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify(changes),
  });
  if (!res.ok) throw new Error(await errorText(res, "Kunde inte spara"));
  return res.json();
}

// { result: { email: "ok" | error, teams: "ok" | error } }
export async function sendTestNotification(token) {
  const res = await fetch(`${API_URL}/notifications/test`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error(await errorText(res, "Testet misslyckades"));
  return res.json();
}
