// app/api/auth.js
// ------------------------------------------------------------
// AUTH API WRAPPERS
// These functions communicate with the backend authentication
// endpoints (login + token validation).
// ------------------------------------------------------------

const API_URL = "http://localhost:8000";

// ------------------------------------------------------------
// Login user and receive JWT token
// ------------------------------------------------------------
export async function login(username, password) {
  // Sends login credentials to backend and receives JWT token
  const res = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password })
  });

  if (!res.ok) throw new Error("Login failed");
  return res.json();
}

// ------------------------------------------------------------
// Validate JWT token and fetch user info
// ------------------------------------------------------------
export async function getMe(token) {
  // Validates JWT token and returns user info
  const res = await fetch(`${API_URL}/auth/me`, {
    headers: { Authorization: `Bearer ${token}` }
  });

  if (!res.ok) throw new Error("Unauthorized");
  return res.json();
}
