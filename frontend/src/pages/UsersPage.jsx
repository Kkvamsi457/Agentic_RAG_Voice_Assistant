import React, { useEffect, useState } from "react";
import { Bot, Calculator, Check, ChevronDown, ChevronLeft, ChevronRight, Code2, Copy, FileText, Menu, MessageSquare, MoreHorizontal, Pencil, Plus, Search, Send, Sparkles, Trash2, X, UserRound, Settings2, LogOut, ShieldCheck, Save, PlusCircle, ArrowLeft, Users, Shield, RefreshCw, ClipboardList, Bug, Mic, MicOff, Volume2 } from "lucide-react";
import { API, authenticatedFetch } from "../services/apiClient.js";
import ForbiddenScreen from "../components/common/ForbiddenScreen.jsx";
function UsersPage({ user, token }) {
  const [items, setItems] = useState([]);
  const [roles, setRoles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [form, setForm] = useState({
    username: "",
    display_name: "",
    password: "",
    role_id: "",
  });
  const headers = {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  };

  async function load() {
    setLoading(true);
    setError("");
    try {
      const [usersResponse, rolesResponse] = await Promise.all([
        authenticatedFetch(`${API}/api/users`, { headers }),
        authenticatedFetch(`${API}/api/roles`, { headers }),
      ]);
      const usersData = await usersResponse.json();
      const rolesData = await rolesResponse.json();
      if (!usersResponse.ok)
        throw new Error(
          usersResponse.status === 403
            ? "403 Forbidden — you do not have access to Users."
            : usersData.detail ||
                `Unable to load users (HTTP ${usersResponse.status})`,
        );
      if (!rolesResponse.ok)
        throw new Error(
          rolesResponse.status === 403
            ? "403 Forbidden — you do not have access to Roles."
            : rolesData.detail ||
                `Unable to load roles (HTTP ${rolesResponse.status})`,
        );
      setItems(usersData.users || []);
      const activeRoles = (rolesData.roles || []).filter(
        (role) => role.is_active,
      );
      setRoles(activeRoles);
      setForm((previous) => ({
        ...previous,
        role_id:
          previous.role_id ||
          activeRoles.find((r) => r.code === "002")?.id ||
          activeRoles[0]?.id ||
          "",
      }));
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

  async function createUser(e) {
    e.preventDefault();
    setError("");
    setNotice("");
    setSaving(true);
    try {
      const response = await authenticatedFetch(`${API}/api/users`, {
        method: "POST",
        headers,
        body: JSON.stringify(form),
      });
      const data = await response.json();
      if (!response.ok)
        throw new Error(
          response.status === 403
            ? "403 Forbidden — you do not have permission to create users."
            : data.detail || "Unable to create user",
        );
      setNotice(`User "${data.username}" created successfully.`);
      setForm({
        username: "",
        display_name: "",
        password: "",
        role_id: roles.find((r) => r.code === "002")?.id || roles[0]?.id || "",
      });
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <main className="admin-page">
      <div className="admin-heading">
        <div>
          <p className="admin-eyebrow">ACCESS CONTROL</p>
          <h1>Users</h1>
          <p>View registered accounts and add users to Atlas Agentic RAG.</p>
        </div>
        <button className="secondary-btn" onClick={load} disabled={loading}>
          <RefreshCw size={15} /> Refresh
        </button>
      </div>
      {error && <div className="notice error-notice">{error}</div>}
      {notice && <div className="notice success-notice">{notice}</div>}
      <div className="admin-grid">
        <form className="admin-card user-create-form" onSubmit={createUser}>
          <div className="admin-card-title">
            <Users size={19} />
            <div>
              <h2>Add user</h2>
              <p>Create a new account with a role from the database.</p>
            </div>
          </div>
          <label>Username</label>
          <input
            value={form.username}
            onChange={(e) => setForm({ ...form, username: e.target.value })}
            minLength={1}
            maxLength={80}
            autoComplete="off"
            required
          />
          <label>Display name</label>
          <input
            value={form.display_name}
            onChange={(e) => setForm({ ...form, display_name: e.target.value })}
            minLength={1}
            maxLength={120}
            required
          />
          <label>Password</label>
          <input
            type="password"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
            minLength={8}
            maxLength={256}
            autoComplete="new-password"
            required
          />
          <label>Role</label>
          <select
            value={form.role_id}
            onChange={(e) => setForm({ ...form, role_id: e.target.value })}
            required
          >
            <option value="" disabled>
              Select a role
            </option>
            {roles.map((role) => (
              <option key={role.id} value={role.id}>
                {role.code} — {role.name}
              </option>
            ))}
          </select>
          <button
            className="primary-btn"
            type="submit"
            disabled={saving || !roles.length}
          >
            {saving ? "Creating user…" : "Create user"}
          </button>
          {!roles.length && !loading && (
            <small className="form-hint">
              No active roles are available. Check the Roles collection.
            </small>
          )}
        </form>
        <section className="admin-card user-list-card">
          <div className="admin-card-title">
            <Users size={19} />
            <div>
              <h2>Existing users</h2>
              <p>
                {items.length} account{items.length === 1 ? "" : "s"} registered
              </p>
            </div>
          </div>
          {loading ? (
            <p className="empty-state">Loading users…</p>
          ) : items.length === 0 ? (
            <p className="empty-state">No users found.</p>
          ) : (
            <div className="admin-table-wrap">
              <table className="admin-table">
                <thead>
                  <tr>
                    <th>User</th>
                    <th>Role</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <strong>{item.display_name || item.username}</strong>
                        <small>@{item.username}</small>
                      </td>
                      <td>
                        <span className="role-code">
                          {item.role_code || "—"}
                        </span>
                        <small>{item.role_name}</small>
                      </td>
                      <td>
                        <span
                          className={`status-pill ${item.is_active ? "enabled" : "disabled"}`}
                        >
                          {item.is_active ? "Active" : "Inactive"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </main>
  );
}


export default UsersPage;
