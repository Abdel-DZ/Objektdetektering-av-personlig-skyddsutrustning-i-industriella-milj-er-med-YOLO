// app/api/stats.js
// ------------------------------------------------------------
// STATS API WRAPPERS
// Fetch dashboard KPI and timeline statistics from incidents.
// ------------------------------------------------------------

import { API_URL } from "./config";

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