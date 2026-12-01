import React from "react";
import { Sparkles, X, Plus, MessageSquare, MoreHorizontal, Pencil, Trash2 } from "lucide-react";

export default function ChatHistory({ sidebarOpen, setSidebarOpen, history, activeId, setActiveId, activeChatKey, createChat, menuId, setMenuId, renamingId, setRenamingId, renameValue, setRenameValue, saveRename, startRename, deleteChat, clearAll }) {
  return (
  <aside className={`sidebar ${sidebarOpen ? "open" : "closed"}`}>
        <div className="sidebar-header">
          <div className="brand">
            <div className="brandmark">
              <Sparkles size={19} />
            </div>

            <div>
              <strong>Atlas</strong>

              <span>Agentic RAG</span>
            </div>
          </div>

          <button
            className="mobile-close"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X size={18} />
          </button>
        </div>

        <button className="new-chat" onClick={createChat}>
          <Plus size={17} />

          <span>New chat</span>

          <kbd>Ctrl K</kbd>
        </button>

        <div className="history-area">
          <div className="section-heading">
            <span>Chat history</span>

            <span className="history-count">{history.length}</span>
          </div>

          <div className="history-list">
            {history.length === 0 ? (
              <div className="history-empty">
                <MessageSquare size={19} />

                <p>No conversations yet.</p>

                <span>Your chats will appear here.</span>
              </div>
            ) : (
              history.map((chat) => (
                <div
                  key={chat.id}
                  className={`history-item ${chat.id === activeId ? "active" : ""}`}
                  onClick={() => {
                    setActiveId(chat.id);

                    try {
                      localStorage.setItem(activeChatKey, chat.id);
                    } catch {}

                    setMenuId(null);

                    if (window.innerWidth < 900) setSidebarOpen(false);
                  }}
                >
                  <MessageSquare size={16} />

                  {renamingId === chat.id ? (
                    <input
                      autoFocus
                      className="rename-input"
                      value={renameValue}
                      onChange={(e) => setRenameValue(e.target.value)}
                      onClick={(e) => e.stopPropagation()}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") saveRename();

                        if (e.key === "Escape") setRenamingId(null);
                      }}
                      onBlur={saveRename}
                    />
                  ) : (
                    <span className="history-title">{chat.title}</span>
                  )}

                  <button
                    className="history-menu"
                    onClick={(e) => {
                      e.stopPropagation();

                      setMenuId(menuId === chat.id ? null : chat.id);
                    }}
                    aria-label="Chat options"
                  >
                    <MoreHorizontal size={16} />
                  </button>

                  {menuId === chat.id && (
                    <div
                      className="chat-menu"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <button onClick={() => startRename(chat)}>
                        <Pencil size={14} /> Rename
                      </button>

                      <button
                        className="danger"
                        onClick={() => deleteChat(chat.id)}
                      >
                        <Trash2 size={14} /> Delete
                      </button>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>

        <div className="sidebar-footer">
          <button
            className="clear-history"
            onClick={clearAll}
            disabled={!history.length}
          >
            <Trash2 size={15} />

            <span>Clear all history</span>
          </button>

          <div className="sidebar-note">
            Your conversations are saved locally in this browser.
          </div>
        </div>
  </aside>
  );
}
