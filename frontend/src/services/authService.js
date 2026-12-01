import { API, authenticatedFetch } from "./apiClient.js";

export async function login(username, password) {
  const response = await fetch(`${API}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Unable to sign in.");
  return data;
}

export async function getCurrentUser() {
  const response = await authenticatedFetch(`${API}/api/auth/me`);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Unable to validate session.");
  return data;
}
