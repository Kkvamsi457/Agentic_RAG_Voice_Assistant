import React, { createContext, useContext, useMemo, useState } from "react";

const AuthContext = createContext(null);
export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem("atlas_access_token") || "");
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem("atlas_user") || "null"); } catch { return null; }
  });
  const value = useMemo(() => ({
    token, user,
    setSession(nextToken, nextUser) {
      localStorage.setItem("atlas_access_token", nextToken);
      localStorage.setItem("atlas_user", JSON.stringify(nextUser));
      setToken(nextToken); setUser(nextUser);
    },
    clearSession() {
      localStorage.removeItem("atlas_access_token");
      localStorage.removeItem("atlas_user");
      setToken(""); setUser(null);
    },
  }), [token, user]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider.");
  return value;
}
