// app/api/stats.js
// ------------------------------------------------------------
// STATS API WRAPPERS
// Fetch dashboard KPI and timeline statistics from incidents.
// ------------------------------------------------------------

const API_URL = "http://localhost:8000";

// ------------------------------------------------------------
// Fetch aggregated incident stats for last 7 days
// ------------------------------------------------------------
export async function getIncidentStats(token) {
    const res = await fetch(`${API_URL}/incidents/stats`, {
        headers: { Authorization: `Bearer ${token}` }
    });

    if (!res.ok) throw new Error("Failed to fetch incident stats");
    return res.json();
}