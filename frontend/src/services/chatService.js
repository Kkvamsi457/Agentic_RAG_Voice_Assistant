import { API, authenticatedFetch } from "./apiClient.js";

async function request(path, options = {}) {
  const response = await authenticatedFetch(`${API}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Chat request failed.");
  return data;
}

export const routeMessage = (message, history = []) => request("/api/route", { method: "POST", body: JSON.stringify({ message, history }) });
export const sendMessage = (payload) => request("/api/chat", { method: "POST", body: JSON.stringify(payload) });
export const listChatSessions = (limit = 100, offset = 0) => request(`/api/chat/sessions?limit=${limit}&offset=${offset}`);
export const getChatSession = (id, limit = 100) => request(`/api/chat/sessions/${encodeURIComponent(id)}?limit=${limit}`);
export const renameChatSession = (id, title) => request(`/api/chat/sessions/${encodeURIComponent(id)}`, { method: "PATCH", body: JSON.stringify({ title }) });
export const deleteChatSession = (id) => request(`/api/chat/sessions/${encodeURIComponent(id)}`, { method: "DELETE" });
