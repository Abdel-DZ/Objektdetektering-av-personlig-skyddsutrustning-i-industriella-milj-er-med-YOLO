// app/api/stats.js
// ------------------------------------------------------------
// STATS API WRAPPERS
// Fetch dashboard KPI and timeline statistics from incidents.
// ------------------------------------------------------------

import { API_URL } from "./config";

// ------------------------------------------------------------
// Fetch aggregated incident stats for last 7 days
// ------------------------------------------------------------
export async function getIncidentStats(token, cameraId) {
    const query = cameraId ? `?camera_id=${cameraId}` : "";
    const res = await fetch(`${API_URL}/incidents/stats${query}`, {
        headers: { Authorization: `Bearer ${token}` }
    });

    if (!res.ok) throw new Error("Failed to fetch incident stats");
    return res.json();
}

// ------------------------------------------------------------
// Trend per month (anonymous totals): { months: [{ month: "2026-01",
//   persons_without_ppe, periods, by_item: { helmet: n }, incidents,
//   compliance_pct | null }] }
// ------------------------------------------------------------
export async function getTrend(token, months = 12, cameraId) {
    const query = `?months=${months}` + (cameraId ? `&camera_id=${cameraId}` : "");
    const res = await fetch(`${API_URL}/incidents/trend${query}`, {
        headers: { Authorization: `Bearer ${token}` }
    });
    if (!res.ok) throw new Error("Failed to fetch trend");
    return res.json();
}
