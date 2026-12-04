// frontend/api/cameras.js

// ------------------------------------------------------------
// CAMERA API WRAPPERS
// Everyone logged in can list; admin / manager can add, change, remove.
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

async function call(token, path, method = "GET", body) {
  const res = await fetch(`${API_URL}/cameras${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) throw new Error(await errorText(res, "Kamerafel"));
  return res.json();
}

// { cameras: [{ id, name, enabled, ppe_profile, sahi, status, error, fps, device, source? }], can_edit }
// ppe_profile "global" / sahi "default" = follow the global setting
export const listCameras = (token) => call(token, "");
export const addCamera = (token, camera) => call(token, "", "POST", camera);
export const updateCamera = (token, id, changes) => call(token, `/${id}`, "PUT", changes);
export const getOverview = (token) => call(token, "/overview");
export const deleteCamera = (token, id) => call(token, `/${id}`, "DELETE");
