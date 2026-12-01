import React, { useEffect, useState } from "react";
import { Bot, Calculator, Check, ChevronDown, ChevronLeft, ChevronRight, Code2, Copy, FileText, Menu, MessageSquare, MoreHorizontal, Pencil, Plus, Search, Send, Sparkles, Trash2, X, UserRound, Settings2, LogOut, ShieldCheck, Save, PlusCircle, ArrowLeft, Users, Shield, RefreshCw, ClipboardList, Bug, Mic, MicOff, Volume2 } from "lucide-react";
import { API, authenticatedFetch } from "../services/apiClient.js";
import ForbiddenScreen from "../components/common/ForbiddenScreen.jsx";
function LogsPage({ kind, token }) {
  const audit = kind === "audit";
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("");
  const [page, setPage] = useState(0);
  const pageSize = 25;
  const endpoint = audit ? "/api/admin/audit-logs" : "/api/admin/error-logs";
  async function load(nextPage = page) {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams({
        limit: String(pageSize),
        offset: String(nextPage * pageSize),
      });
      if (filter.trim())
        params.set(audit ? "event_code" : "error_code", filter.trim());
      const response = await authenticatedFetch(`${API}${endpoint}?${params}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to load logs");
      setItems(data.items || []);
      setTotal(data.total || 0);
    } catch (e) {
      setError(e.message || "Unable to load logs");
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    load(page);
  }, [kind, page]);
  const formatDate = (value) => {
    if (!value) return "—";
    try {
      return new Date(value).toLocaleString();
    } catch {
      return value;
    }
  };
  return (
    <main className="admin-page">
      <div className="admin-heading">
        <div>
          <span className="eyebrow">ADMINISTRATION / MONITORING</span>
          <h1>{audit ? "Audit Logs" : "Error Logs"}</h1>
          <p>
            {audit
              ? "Read-only history of successful auditable actions."
              : "Structured application failures and diagnostics."}
          </p>
        </div>
        <button
          className="primary-btn"
          onClick={() => load(page)}
          disabled={loading}
        >
          <RefreshCw size={16} /> Refresh
        </button>
      </div>
      <section className="admin-card logs-card">
        <div className="logs-toolbar">
          <input
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder={
              audit ? "Filter by event code…" : "Filter by error code…"
            }
          />
          <button
            className="secondary-btn"
            onClick={() => {
              setPage(0);
              load(0);
            }}
            disabled={loading}
          >
            Apply filter
          </button>
          <span>
            {total} record{total === 1 ? "" : "s"}
          </span>
        </div>
        {error && <div className="inline-error">{error}</div>}
        {loading ? (
          <p className="logs-empty">Loading logs…</p>
        ) : items.length === 0 ? (
          <p className="logs-empty">No log records found.</p>
        ) : (
          <div className="logs-list">
            {items.map((item) => (
              <article className="log-record" key={item.id}>
                <div className="log-record-head">
                  <strong>{audit ? item.eventCode : item.errorCode}</strong>
                  {!audit && (
                    <span
                      className={`severity-pill severity-${String(item.errorSeverity || "medium").toLowerCase()}`}
                    >
                      {item.errorSeverity || "MEDIUM"}
                    </span>
                  )}
                  <time>{formatDate(item.createdAt)}</time>
                </div>
                <p>{audit ? item.message : item.resolvedMessage}</p>
                <div className="log-meta">
                  <span>
                    <b>Actor:</b> {item.actor?.username || "anonymous"}
                    {item.actor?.role ? ` · ${item.actor.role}` : ""}
                  </span>
                  {item.entity?.type && (
                    <span>
                      <b>Entity:</b> {item.entity.type} {item.entity.id || ""}
                    </span>
                  )}
                  {item.traceId && (
                    <span>
                      <b>Trace:</b> {item.traceId}
                    </span>
                  )}
                  {item.request?.method && (
                    <span>
                      <b>Request:</b> {item.request.method} {item.request.path}
                    </span>
                  )}
                </div>
                <details>
                  <summary>Details</summary>
                  <pre>
                    {JSON.stringify(
                      audit
                        ? {
                            values: item.values,
                            entity: item.entity,
                            request: item.request,
                          }
                        : {
                            parameters: item.parameters,
                            sourceName: item.sourceName,
                            request: item.request,
                          },
                      null,
                      2,
                    )}
                  </pre>
                </details>
              </article>
            ))}
          </div>
        )}
        <div className="logs-pagination">
          <button
            className="secondary-btn"
            onClick={() => setPage((p) => Math.max(0, p - 1))}
            disabled={page === 0 || loading}
          >
            Previous
          </button>
          <span>
            Page {page + 1} of {Math.max(1, Math.ceil(total / pageSize))}
          </span>
          <button
            className="secondary-btn"
            onClick={() => setPage((p) => p + 1)}
            disabled={loading || (page + 1) * pageSize >= total}
          >
            Next
          </button>
        </div>
        {audit && (
          <p className="logs-footnote">
            Audit entries are immutable. This interface does not provide edit or
            delete actions.
          </p>
        )}
      </section>
    </main>
  );
}


export default LogsPage;
