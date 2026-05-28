// app/api/users.js
// ------------------------------------------------------------
// USER API WRAPPERS
// Fetch user lists and individual user details.
// ------------------------------------------------------------

const API_URL = "http://localhost:8000";

// ------------------------------------------------------------
// Fetch all users
// ------------------------------------------------------------
export async function getUsers(token) {

  // Fetch list of all users
  const res = await fetch(`${API_URL}/users`, {
    headers: { Authorization: `Bearer ${token}` }
  });

  if (!res.ok) throw new Error("Failed to fetch users");
  return res.json();
}

// ------------------------------------------------------------
// Fetch a single user by ID
// ------------------------------------------------------------
export async function getUserById(id, token) {

  // Fetch a single user by ID
  const res = await fetch(`${API_URL}/users/${id}`, {
    headers: { Authorization: `Bearer ${token}` }
  });

  if (!res.ok) throw new Error("User not found");
  return res.json();
}
