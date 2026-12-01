import React, { useEffect, useMemo, useRef, useState } from "react";
import { Bot, Calculator, Check, ChevronDown, ChevronLeft, ChevronRight, Code2, Copy, FileText, Menu, MessageSquare, MoreHorizontal, Pencil, Plus, Search, Send, Sparkles, Trash2, X, UserRound, Settings2, LogOut, ShieldCheck, Save, PlusCircle, ArrowLeft, Users, Shield, RefreshCw, ClipboardList, Bug, Mic, MicOff, Volume2 } from "lucide-react";
import { API, authenticatedFetch } from "./services/apiClient.js";
import { ACTIVE_CHAT_KEY } from "./utils/constants.js";
import { isAdminUser } from "./utils/permissions.js";
import ChatPage from "./pages/ChatPage.jsx";
import LogsPage from "./pages/LogsPage.jsx";
import PromptsPage from "./pages/PromptsPage.jsx";
import UsersPage from "./pages/UsersPage.jsx";
import RolesPage from "./pages/RolesPage.jsx";
import ForbiddenScreen from "./components/common/ForbiddenScreen.jsx";
import { useAuth } from "./context/AuthContext.jsx";
import { login as loginRequest } from "./services/authService.js";
import LoginPage from "./pages/LoginPage.jsx";


function App() {
  const { token, user, setSession, clearSession } = useAuth();
  const [page, setPage] = useState("chat");
  const [profileOpen, setProfileOpen] = useState(false);
  const [loginName, setLoginName] = useState("");
  const [loginPassword, setLoginPassword] = useState("");
  const [loginError, setLoginError] = useState("");
  const [loginBusy, setLoginBusy] = useState(false);

  // Centralized automatic logout: every authenticated API request that
  // receives HTTP 401 triggers this handler. Chat history remains in MongoDB.
  useEffect(() => {
    const handleAuthExpired = () => {
      const storedToken = localStorage.getItem("atlas_access_token");
      if (!storedToken) return; // Prevent repeated handling of concurrent 401s.

      let username = "";
      try {
        username = String(
          JSON.parse(localStorage.getItem("atlas_user") || "null")?.username || "",
        ).trim().toLowerCase();
      } catch {}

      if (username) {
        localStorage.removeItem(`${ACTIVE_CHAT_KEY}:${username}`);
      }
      clearSession();
      setLoginName("");
      setLoginPassword("");
      setLoginError("Your session has expired. Please sign in again.");
      setPage("chat");
      setProfileOpen(false);
    };

    window.addEventListener("atlas:auth-expired", handleAuthExpired);
    return () => window.removeEventListener("atlas:auth-expired", handleAuthExpired);
  }, []);

  useEffect(() => {
    if (!token) return;
    authenticatedFetch(`${API}/api/auth/me`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => {
        if (!r.ok) throw new Error("Session expired");
        return r.json();
      })
      .then((u) => {
        setSession(token, u);
      })
      .catch(() => {
        clearSession();
      });
  }, []);
  async function login(e) {
    e.preventDefault();
    setLoginError("");
    setLoginBusy(true);
    try {
      const data = await loginRequest(loginName, loginPassword);
      setSession(data.access_token, data.user);
      setPage("chat");
    } catch (err) {
      setLoginError(err.message || "Unable to sign in");
    } finally {
      setLoginBusy(false);
    }
  }
  function logout() {
    // Preserve this account's saved chat history, but clear the selected chat.
    // On the next login, the sidebar history remains available while the main
    // panel starts on a fresh chat landing page.
    const username = String(user?.username || "")
      .trim()
      .toLowerCase();
    if (username) {
      localStorage.removeItem(`${ACTIVE_CHAT_KEY}:${username}`);
    }

    clearSession();

    // Clear controlled login fields as well as authentication state.
    setLoginName("");
    setLoginPassword("");
    setLoginError("");
    setPage("chat");
    setProfileOpen(false);
  }
  if (!token || !user) {
    return <LoginPage loginName={loginName} setLoginName={setLoginName} loginPassword={loginPassword} setLoginPassword={setLoginPassword} loginError={loginError} loginBusy={loginBusy} onSubmit={login} />;
  }
  return (
    <div className="signed-in-app">
      {page !== "chat" ? (
        <>
          <header className="top-app-bar">
            <button
              className="top-nav-btn active"
              onClick={() => setPage("chat")}
            >
              <ArrowLeft size={17} /> Back to Assistant
            </button>
            {isAdminUser(user) && (
              <div className="admin-page-nav">
                <button
                  className={`top-nav-btn ${page === "users" ? "active" : ""}`}
                  onClick={() => setPage("users")}
                >
                  <Users size={16} /> Users
                </button>
                <button
                  className={`top-nav-btn ${page === "roles" ? "active" : ""}`}
                  onClick={() => setPage("roles")}
                >
                  <Shield size={16} /> Roles
                </button>
                <button
                  className={`top-nav-btn ${page === "prompts" ? "active" : ""}`}
                  onClick={() => setPage("prompts")}
                >
                  <Settings2 size={16} /> Prompts
                </button>
                <button
                  className={`top-nav-btn ${page === "audit-logs" ? "active" : ""}`}
                  onClick={() => setPage("audit-logs")}
                >
                  <ClipboardList size={16} /> Audit Logs
                </button>
                <button
                  className={`top-nav-btn ${page === "error-logs" ? "active" : ""}`}
                  onClick={() => setPage("error-logs")}
                >
                  <Bug size={16} /> Error Logs
                </button>
              </div>
            )}
            <div className="profile-wrap">
              <button
                className="profile-trigger"
                onClick={() => setProfileOpen((v) => !v)}
              >
                <span className="profile-avatar">
                  <UserRound size={17} />
                </span>
                <span className="profile-label">
                  {user.display_name || user.username}
                </span>
                <ChevronDown size={15} />
              </button>
              {profileOpen && (
                <div className="profile-dropdown">
                  <div className="profile-detail">
                    <strong>{user.display_name || user.username}</strong>
                    <span>{user.username}</span>
                    <small>Role: {user.role_name || user.role_code}</small>
                  </div>
                  <button onClick={logout}>
                    <LogOut size={15} /> Logout
                  </button>
                </div>
              )}
            </div>
          </header>
          {!isAdminUser(user) ? (
            <ForbiddenScreen message="user do not have access." />
          ) : page === "prompts" ? (
            <PromptsPage
              user={user}
              token={token}
              onBack={() => setPage("chat")}
            />
          ) : page === "users" ? (
            <UsersPage user={user} token={token} />
          ) : page === "roles" ? (
            <RolesPage user={user} token={token} />
          ) : page === "audit-logs" ? (
            <LogsPage kind="audit" token={token} />
          ) : (
            <LogsPage kind="error" token={token} />
          )}
        </>
      ) : (
        <div className="chat-app-area">
          <ChatPage
            key={String(user.username || "").toLowerCase()}
            user={user}
            onPromptsClick={() => {
              setProfileOpen(false);
              setPage("prompts");
            }}
            onUsersClick={() => {
              setProfileOpen(false);
              setPage("users");
            }}
            onRolesClick={() => {
              setProfileOpen(false);
              setPage("roles");
            }}
            onAuditLogsClick={() => {
              setProfileOpen(false);
              setPage("audit-logs");
            }}
            onErrorLogsClick={() => {
              setProfileOpen(false);
              setPage("error-logs");
            }}
            profileOpen={profileOpen}
            onProfileToggle={() => setProfileOpen((v) => !v)}
            onLogout={logout}
          />
        </div>
      )}
    </div>
  );
}

export default App;
