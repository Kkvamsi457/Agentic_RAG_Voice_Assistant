import React from "react";
import { ShieldAlert } from "lucide-react";

function ForbiddenScreen({ message = "You do not have access to this page." }) {
  return (
    <main
      className="access-denied-page"
      role="alert"
      style={{
        minHeight: "calc(100vh - 80px)",
        width: "100%",
        boxSizing: "border-box",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "32px 24px",
        background: "#fff5f5",
      }}
    >
      <section
        style={{
          width: "100%",
          maxWidth: 540,
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          textAlign: "center",
          gap: 18,
          padding: "44px 36px",
          border: "1px solid #fecaca",
          borderRadius: 22,
          background: "#ffffff",
          boxShadow: "0 16px 44px rgba(185, 28, 28, 0.10)",
        }}
      >
        <div
          style={{
            width: 68,
            height: 68,
            borderRadius: 20,
            display: "grid",
            placeItems: "center",
            background: "#fee2e2",
            color: "#dc2626",
          }}
        >
          <ShieldAlert size={36} strokeWidth={1.9} />
        </div>

        <h1
          style={{
            margin: 0,
            color: "#b91c1c",
            fontSize: 30,
            lineHeight: 1.25,
            fontWeight: 700,
          }}
        >
          403 Forbidden
        </h1>

        <p
          style={{
            margin: 0,
            color: "#7f1d1d",
            fontSize: 16,
            lineHeight: 1.65,
          }}
        >
          {message}
        </p>
      </section>
    </main>
  );
}

export default ForbiddenScreen;
