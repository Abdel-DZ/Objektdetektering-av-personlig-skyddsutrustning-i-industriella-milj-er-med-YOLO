// frontend/api/settings.js

// ------------------------------------------------------------
// DETECTION SETTINGS API WRAPPERS
// SAHI (small / far-away objects) and same-day re-identification.
// ------------------------------------------------------------

import { API_URL } from "./config";

// { sahi_enabled, reid_enabled, reid_match_threshold, can_edit }
export async function getDetectionSettings(token) {
    const res = await fetch(`${API_URL}/realtime/detection-settings`, {
        headers: { Authorization: `Bearer ${token}` }
    });

    if (!res.ok) throw new Error("Failed to fetch detection settings");
    return res.json();
}

// changes: any of { sahi_enabled, reid_enabled, reid_match_threshold }
export async function saveDetectionSettings(token, changes) {
    const res = await fetch(`${API_URL}/realtime/detection-settings`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`
        },
        body: JSON.stringify(changes)
    });

    if (res.status === 403) throw new Error("Endast admin/manager kan ändra inställningar");
    if (!res.ok) throw new Error("Failed to save detection settings");
    return res.json();
}
