import { API, authenticatedFetch } from "./apiClient.js";

async function read(path, options = {}) {
  const response = await authenticatedFetch(`${API}${path}`, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Document request failed.");
  return data;
}
export const listDocuments = () => read("/api/documents");
export const getDocumentStatus = () => read("/api/documents/status");
export const ingestDocuments = (force = false) => read("/api/ingest", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ force }) });
