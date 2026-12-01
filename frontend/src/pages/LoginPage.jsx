import React from "react";
import { ShieldCheck } from "lucide-react";

export default function LoginPage({ loginName, setLoginName, loginPassword, setLoginPassword, loginError, loginBusy, onSubmit }) {
  return (
      <div className="auth-page">
        <form className="auth-card" onSubmit={onSubmit} autoComplete="off">
          <div className="auth-logo"><ShieldCheck size={25} /></div>
          <h1>Atlas Agentic RAG</h1>
          <p>Sign in to continue to your assistant.</p>
          <label>Username</label>
          <input value={loginName} onChange={(e) => setLoginName(e.target.value)} autoComplete="off" required />
          <label>Password</label>
          <input type="password" value={loginPassword} onChange={(e) => setLoginPassword(e.target.value)} autoComplete="new-password" required />
          {loginError && <div className="auth-error">{loginError}</div>}
          <button className="primary-btn" disabled={loginBusy}>{loginBusy ? "Signing in…" : "Sign in"}</button>
        </form>
      </div>
  );
}
