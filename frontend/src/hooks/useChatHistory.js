import { useEffect, useState } from "react";
import { loadHistory } from "../utils/formatters.js";

/** Account-scoped local cache for fast chat rendering; MongoDB remains authoritative. */
export function useChatHistory(storageKey) {
  const [history, setHistory] = useState(() => loadHistory(storageKey));
  useEffect(() => {
    try { localStorage.setItem(storageKey, JSON.stringify(history)); } catch { /* storage may be unavailable */ }
  }, [storageKey, history]);
  return [history, setHistory];
}
