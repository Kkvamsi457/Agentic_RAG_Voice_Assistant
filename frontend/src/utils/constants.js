import { Bot, Search, Calculator, Code2 } from "lucide-react";
export const HISTORY_KEY = "atlas-agentic-rag-history-v4";
export const ACTIVE_CHAT_KEY = "atlas-agentic-rag-active-chat-v2";
export const NEW_CHAT_STATE = "__new_chat__";
export const examples = [
  "What are the 6 pillars of the AWS Well-Architected Framework, and which pillar covers incident response?",
  "Look up the asyncio.TaskGroup class in the Python reference documentation and write a minimal code example showing two tasks concurrently.",
  "Using NIST SP 800-145, define the essential characteristics of cloud computing and state if on-demand self-service requires human interaction.",
  "Calculate (1250 * 0.18) + 47.5.",
];
export const toolMeta = {
  vector_search: { label: "RAG Search", icon: Search, className: "rag" },
  calculator: { label: "Calculator", icon: Calculator, className: "calc" },
  python: { label: "Python Interpreter Tool", icon: Code2, className: "python" },
  direct: { label: "Direct Answer", icon: Bot, className: "direct" },
};
