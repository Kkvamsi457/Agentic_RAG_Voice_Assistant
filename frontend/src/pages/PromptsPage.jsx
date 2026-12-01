import React, { useEffect, useState } from "react";
import { Bot, Calculator, Check, ChevronDown, ChevronLeft, ChevronRight, Code2, Copy, FileText, Menu, MessageSquare, MoreHorizontal, Pencil, Plus, Search, Send, Sparkles, Trash2, X, UserRound, Settings2, LogOut, ShieldCheck, Save, PlusCircle, ArrowLeft, Users, Shield, RefreshCw, ClipboardList, Bug, Mic, MicOff, Volume2 } from "lucide-react";
import { API, authenticatedFetch } from "../services/apiClient.js";
import ForbiddenScreen from "../components/common/ForbiddenScreen.jsx";
function PromptsPage({ user, token, onBack }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({
    code: "",
    name: "",
    category: "general",
    content: "",
    is_active: true,
  });
  const headers = {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  };
  async function load() {
    setLoading(true);
    setError("");
    try {
      const r = await authenticatedFetch(`${API}/api/prompts`, { headers });
      const d = await r.json();
      if (!r.ok)
        throw new Error(
          r.status === 403
            ? "403 Forbidden — you do not have access to prompts."
            : d.detail || "Unable to load prompts",
        );
      setItems(d.prompts || []);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    load();
  }, []);
  if (!loading && error.startsWith("403 Forbidden")) {
    return (
      <ForbiddenScreen
        message={
          error.replace(/^403 Forbidden\s*[—-]?\s*/i, "") ||
          "user do not have access."
        }
      />
    );
  }
  function reset() {
    setEditing(null);
    setForm({
      code: "",
      name: "",
      category: "general",
      content: "",
      is_active: true,
    });
  }
  async function save(e) {
    e.preventDefault();
    setError("");
    setNotice("");
    try {
      const url = editing
        ? `${API}/api/prompts/${editing.id}`
        : `${API}/api/prompts`;
      const payload = editing
        ? {
            name: form.name,
            category: form.category,
            content: form.content,
            is_active: form.is_active,
          }
        : form;
      const r = await authenticatedFetch(url, {
        method: editing ? "PUT" : "POST",
        headers,
        body: JSON.stringify(payload),
      });
      const d = await r.json();
      if (!r.ok)
        throw new Error(
          r.status === 403
            ? "403 Forbidden — you do not have permission to manage prompts."
            : d.detail || "Could not save prompt",
        );
      setNotice(
        editing
          ? "Prompt updated successfully."
          : "Prompt created successfully.",
      );
      reset();
      await load();
    } catch (e) {
      setError(e.message);
    }
  }
  async function remove(item) {
    if (!confirm(`Delete prompt “${item.name}”?`)) return;
    try {
      const r = await authenticatedFetch(`${API}/api/prompts/${item.id}`, {
        method: "DELETE",
        headers,
      });
      const d = await r.json();
      if (!r.ok)
        throw new Error(
          r.status === 403
            ? "403 Forbidden — you do not have permission to delete prompts."
            : d.detail || "Delete failed",
        );
      setNotice("Prompt deleted.");
      await load();
    } catch (e) {
      setError(e.message);
    }
  }
  return (
    <main className="prompts-page">
      <div className="prompts-heading">
        <div>
          <button className="back-link" onClick={onBack}>
            <ArrowLeft size={16} /> Back to chat
          </button>
          <h1>Prompt Management</h1>
          <p>
            Manage the prompts used by the routing and answer-generation agents.
          </p>
        </div>
        <button
          className="primary-btn add-prompt"
          onClick={() => {
            reset();
            window.scrollTo({ top: 0, behavior: "smooth" });
          }}
        >
          <PlusCircle size={16} /> New prompt
        </button>
      </div>
      {error && <div className="notice error-notice">{error}</div>}
      {notice && <div className="notice success-notice">{notice}</div>}
      <div className="prompt-workspace">
        <section className="prompt-list-card">
          <div className="prompt-list-header">
            <strong>Stored prompts</strong>
            <span>{items.length} prompts</span>
          </div>
          {loading ? (
            <p className="empty-state">Loading prompts…</p>
          ) : (
            items.map((item) => (
              <button
                key={item.id}
                className={`prompt-list-item ${editing?.id === item.id ? "selected" : ""}`}
                onClick={() => {
                  setEditing(item);
                  setForm({ ...item });
                }}
              >
                <span>
                  <strong>{item.name}</strong>
                  <small>
                    {item.code} · {item.category}
                  </small>
                </span>
                <span
                  className={`status-pill ${item.is_active ? "enabled" : "disabled"}`}
                >
                  {item.is_active ? "Active" : "Inactive"}
                </span>
              </button>
            ))
          )}
        </section>
        <form className="prompt-editor-card" onSubmit={save}>
          <h2>{editing ? "Edit prompt" : "Create prompt"}</h2>
          <p>Changes are stored in MongoDB and used by the agent.</p>
          <label>Prompt code</label>
          <input
            value={form.code || ""}
            disabled={!!editing}
            onChange={(e) => setForm({ ...form, code: e.target.value })}
            placeholder="e.g. answer_system"
            required
            minLength={2}
          />
          <label>Display name</label>
          <input
            value={form.name || ""}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            required
          />
          <label>Category</label>
          <input
            value={form.category || "general"}
            onChange={(e) => setForm({ ...form, category: e.target.value })}
          />
          <label>Prompt content</label>
          <textarea
            className="prompt-content-input"
            value={form.content || ""}
            onChange={(e) => setForm({ ...form, content: e.target.value })}
            required
            rows={12}
          />
          <label className="active-toggle">
            <input
              type="checkbox"
              checked={form.is_active !== false}
              onChange={(e) =>
                setForm({ ...form, is_active: e.target.checked })
              }
            />{" "}
            Active prompt
          </label>
          <div className="prompt-form-actions">
            <button type="submit" className="primary-btn">
              <Save size={15} />
              {editing ? "Save changes" : "Create prompt"}
            </button>
            {editing && (
              <button
                type="button"
                className="secondary-btn danger-btn"
                onClick={() => remove(editing)}
              >
                Delete
              </button>
            )}
            {editing && (
              <button type="button" className="secondary-btn" onClick={reset}>
                Cancel
              </button>
            )}
          </div>
        </form>
      </div>
    </main>
  );
}


export default PromptsPage;
