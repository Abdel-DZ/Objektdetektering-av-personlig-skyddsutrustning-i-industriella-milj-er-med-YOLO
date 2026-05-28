// frontend/api/incidents.js

// ------------------------------------------------------------
// INCIDENTS API WRAPPERS
// Fetch incident logs from backend.
// ------------------------------------------------------------

const API_URL = "http://localhost:8000";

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