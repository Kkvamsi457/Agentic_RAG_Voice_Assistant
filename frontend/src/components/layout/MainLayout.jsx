import React from "react";

/** Shared application shell used by the chat workspace. */
export default function MainLayout({ sidebar, header, content, composer, overlay }) {
  return (
    <div className="app-shell">
      {sidebar}
      {overlay}
      <main className="main-panel">
        {header}
        {content}
        {composer}
      </main>
    </div>
  );
}
