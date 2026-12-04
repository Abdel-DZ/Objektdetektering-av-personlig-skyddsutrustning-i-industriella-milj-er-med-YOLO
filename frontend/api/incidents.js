// frontend/api/incidents.js

// ------------------------------------------------------------
// INCIDENTS API WRAPPERS
// Fetch incident logs from backend.
// ------------------------------------------------------------

import { API_URL } from "./config";

// ------------------------------------------------------------
// Fetch all incidents
// ------------------------------------------------------------
export async function getIncidents(token) {
    const res = await fetch(`${API_URL}/incidents/`, {
        headers: { Authorization: `Bearer ${token}` }
    });

    if (!res.ok) throw new Error("Failed to fetch incidents");
    return res.json();
}

// ------------------------------------------------------------
// Fetch incidents filtered by severity
// ------------------------------------------------------------
export async function getIncidentsBySeverity(token, severity) {
    const res = await fetch(`${API_URL}/incidents/severity/${severity}`, {
        headers: { Authorization: `Bearer ${token}` }
    });

    if (!res.ok) throw new Error("Failed to fetch incidents by severity");
    return res.json();
}

// ------------------------------------------------------------
// Fetch incidents filtered by date range
// ------------------------------------------------------------
export async function getIncidentsByRange(token, start, end) {
    const res = await fetch(`${API_URL}/incidents/range?start=${start}&end=${end}`, {
        headers: { Authorization: `Bearer ${token}` }
    });

    if (!res.ok) throw new Error("Failed to fetch incidents by range");
    return res.json();
}
// ------------------------------------------------------------
// Fetch the per-person log for one day (YYYY-MM-DD, default today)
// { day, persons: [{ person_id, periods: [{ missing, started_at,
//   ended_at, ended_by, duration_seconds }] }] }
// ------------------------------------------------------------
export async function getPersonLog(token, day) {
    const query = day ? `?day=${encodeURIComponent(day)}` : "";
    const res = await fetch(`${API_URL}/incidents/persons${query}`, {
        headers: { Authorization: `Bearer ${token}` }
    });

    if (!res.ok) throw new Error("Failed to fetch person log");
    return res.json();
}
