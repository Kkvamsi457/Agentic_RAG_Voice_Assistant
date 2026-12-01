# Atlas Agentic RAG – Internal Live Web Search

## What changes

- Current/time-sensitive questions are still routed as `direct` and keep the existing **Direct Answer** UI label.
- Greetings and ordinary stable questions continue to use the local Ollama model without a web search.
- Document-specific questions continue to use the existing RAG MCP tool.
- Calculator and Python MCP routing are unchanged.
- Live results are summarized by the existing Ollama answer generation step and clickable source links are appended to the answer.
- The existing chat audit event receives `live_web_search_used`, `live_web_sources_count`, and execution steps.

## Files to replace

Copy the files in this patch into the corresponding paths in your project:

- `backend/app/agent/agent.py`
- `backend/app/api/routes/chat.py`
- `backend/requirements.txt`

No frontend replacement is required. The existing `/api/route` and `/api/chat` calls in `ChatPage.jsx`, plus the helper functions in `chatService.js`, already use the required request/response flow. `/api/route` continues returning `tool: "direct"` and `tool_label: "Direct Answer"` for current-information questions.

## Install dependency

From the backend folder, activate your virtual environment and run:

```powershell
pip install -r requirements.txt
```

The new dependency is `ddgs`. Live web search requires an internet connection. No API key or separate search server is required by this implementation.

Restart the FastAPI backend after installing dependencies.

## Test cases

1. `hello` – Direct Answer; no web search.
2. `What is an LLM?` – Direct Answer; no web search unless the router's existing behaviour selects another route.
3. `Who is the President of India?` – Direct Answer; internal live web search; answer includes source links.
4. `What are today's latest news headlines?` – Direct Answer; internal live web search; answer includes source links.
5. `According to the NASA Systems Engineering Handbook, what is ...?` – RAG Search; existing document retrieval.
6. `778 * 9` – Calculator; existing MCP execution.
7. `Write Python code to ...` – Python Interpreter; existing MCP execution.

If live search fails or returns no usable sources, the assistant explicitly reports that it could not verify the current information instead of guessing from the local model's training data.

## Notes

- The web search is an internal capability of Direct Answer, not a new frontend tool or badge.
- Web citations are rendered as Markdown source links in the answer because the current `Citation` schema is designed for document/page citations. The existing RAG citation structure is unchanged.
- `py_compile` syntax checks were run for the updated Python files. A real search test must be run on the user's machine with internet access.
