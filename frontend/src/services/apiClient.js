export const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export async function authenticatedFetch(input, init = {}) {
  // Preserve headers supplied by the caller or original Request.
  const headers = new Headers(
    input instanceof Request ? input.headers : undefined,
  );

  new Headers(init.headers || {}).forEach((value, key) => {
    headers.set(key, value);
  });

  // Automatically attach the logged-in user's access token.
  const token = localStorage.getItem("atlas_access_token");

  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(input, {
    ...init,
    headers,
  });

  // Trigger automatic logout only when the backend genuinely
  // rejects the authenticated request.
  if (response.status === 401) {
    window.dispatchEvent(new Event("atlas:auth-expired"));
  }

  return response;
}
