import React, { useEffect, useState } from "react";
import { Bot, Calculator, Check, ChevronDown, ChevronLeft, ChevronRight, Code2, Copy, FileText, Menu, MessageSquare, MoreHorizontal, Pencil, Plus, Search, Send, Sparkles, Trash2, X, UserRound, Settings2, LogOut, ShieldCheck, Save, PlusCircle, ArrowLeft, Users, Shield, RefreshCw, ClipboardList, Bug, Mic, MicOff, Volume2 } from "lucide-react";
import { API, authenticatedFetch } from "../services/apiClient.js";
import ForbiddenScreen from "../components/common/ForbiddenScreen.jsx";
function RolesPage({ user, token }) {
  const [roles, setRoles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  async function load() {
    setLoading(true);
    setError("");
    try {
      const response = await authenticatedFetch(`${API}/api/roles`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await response.json();
      if (!response.ok)
        throw new Error(
          response.status === 403
            ? "403 Forbidden — you do not have access to Roles."
            : data.detail || `Unable to load roles (HTTP ${response.status})`,
        );
      setRoles(data.roles || []);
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
  return (
    <main className="admin-page">
      <div className="admin-heading">
        <div>
          <p className="admin-eyebrow">ACCESS CONTROL</p>
          <h1>Roles</h1>
          <p>Read-only view of roles currently configured in MongoDB.</p>
        </div>
        <button className="secondary-btn" onClick={load} disabled={loading}>
          <RefreshCw size={15} /> Refresh
        </button>
      </div>
      {error && <div className="notice error-notice">{error}</div>}
      <section className="admin-card roles-card">
        <div className="admin-card-title">
          <Shield size={19} />
          <div>
            <h2>Available roles</h2>
            <p>
              {roles.length} role{roles.length === 1 ? "" : "s"} found · Read
              only
            </p>
          </div>
        </div>
        {loading ? (
          <p className="empty-state">Loading roles…</p>
        ) : roles.length === 0 ? (
          <p className="empty-state">No roles found.</p>
        ) : (
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Role ID</th>
                  <th>Code</th>
                  <th>Name</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {roles.map((role) => (
                  <tr key={role.id}>
                    <td>
                      <code>{role.id}</code>
                    </td>
                    <td>
                      <span className="role-code">{role.code}</span>
                    </td>
                    <td>
                      <strong>{role.name}</strong>
                    </td>
                    <td>
                      <span
                        className={`status-pill ${role.is_active ? "enabled" : "disabled"}`}
                      >
                        {role.is_active ? "Active" : "Inactive"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  );
}




export default RolesPage;
