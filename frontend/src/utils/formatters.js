import { HISTORY_KEY } from "./constants.js";
export function makeId() { return `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`; }
export function loadHistory(historyKey = HISTORY_KEY) {
  try { const value = JSON.parse(localStorage.getItem(historyKey) || "[]"); return Array.isArray(value) ? value : []; } catch { return []; }
}
export function titleFrom(text) { const clean = String(text || "").replace(/\s+/g, " ").trim(); return clean.length > 48 ? `${clean.slice(0, 48)}…` : clean || "New chat"; }
