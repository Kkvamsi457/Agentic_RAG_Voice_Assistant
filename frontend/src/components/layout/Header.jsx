import React from "react";
import { ChevronLeft, Menu, Users, Shield, Settings2, ClipboardList, Bug, UserRound, ChevronDown, LogOut } from "lucide-react";
import { isAdminUser } from "../../utils/permissions.js";
export default function Header({ sidebarOpen, setSidebarOpen, user, onUsersClick, onRolesClick, onPromptsClick, onAuditLogsClick, onErrorLogsClick, profileOpen, onProfileToggle, onLogout }) {
  return (
        <header className="topbar">
          <button
            className="icon-button"
            onClick={() => setSidebarOpen(!sidebarOpen)}
            aria-label="Toggle sidebar"
          >
            {sidebarOpen ? <ChevronLeft size={20} /> : <Menu size={20} />}
          </button>

          <div className="top-title">
            <span className="online-dot" />
            <span>Technical Assistant</span>
          </div>

          <div className="topbar-actions">
            {/* Users, Roles and Prompts remain visible to everyone.
                Clicking navigates to the destination screen; non-admins see
                a 403 Forbidden message there. Audit/Error Logs stay admin-only. */}
            <button className="top-nav-btn" onClick={() => onUsersClick?.()}>
              <Users size={17} /> Users
            </button>
            <button className="top-nav-btn" onClick={() => onRolesClick?.()}>
              <Shield size={17} /> Roles
            </button>
            <button className="top-nav-btn" onClick={() => onPromptsClick?.()}>
              <Settings2 size={17} /> Prompts
            </button>
            {isAdminUser(user) && (
              <>
                <button className="top-nav-btn" onClick={onAuditLogsClick}>
                  <ClipboardList size={17} /> Audit Logs
                </button>
                <button className="top-nav-btn" onClick={onErrorLogsClick}>
                  <Bug size={17} /> Error Logs
                </button>
              </>
            )}
            <div className="profile-wrap">
              <button className="profile-trigger" onClick={onProfileToggle}>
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
                  <button onClick={onLogout}>
                    <LogOut size={15} /> Logout
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>
  );
}
