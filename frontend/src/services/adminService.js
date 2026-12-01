import { API, authenticatedFetch } from "./apiClient.js";

export async function adminRequest(path, options = {}) {
  const response = await authenticatedFetch(`${API}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Administration request failed.");
  return data;
}
export const listUsers = () => adminRequest("/api/users");
export const listRoles = () => adminRequest("/api/roles");
export const listPrompts = () => adminRequest("/api/prompts");
export const listAuditLogs = (query = "") => adminRequest(`/api/admin/audit-logs${query}`);
export const listErrorLogs = (query = "") => adminRequest(`/api/admin/error-logs${query}`);
