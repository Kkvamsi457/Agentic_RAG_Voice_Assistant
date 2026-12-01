
import asyncio
import ast
import json
import re
from urllib.parse import urlparse

from ollama import Client

from ..core.config import OLLAMA_URL, OLLAMA_MODEL, TOP_K
from ..mcp.client import MCPClientManager


# Tool names displayed in the frontend.
TOOL_LABELS = {
    "vector_search": "RAG Search",
    "calculator": "Calculator",
    "python": "Python Interpreter Tool",
    "direct": "Direct Answer",
}

# These names must match the tools exposed by your MCP servers.
MCP_TOOL_NAMES = {
    "vector_search": "search_documentation",
    "calculator": "calculate_expression",
    "python": "execute_python_code",
}


def _prompt(code: str) -> str:
    """Load an active prompt from MongoDB."""
    from ..auth import get_prompt

    return get_prompt(code)


def _router_system() -> str:
    return _prompt("router_system")


def _answer_system() -> str:
    return _prompt("answer_system")


_mcp_manager = MCPClientManager()


def _client():
    return Client(host=OLLAMA_URL)


async def initialize_mcp():
    """Start MCP client sessions and discover available tools."""
    await _mcp_manager.initialize()


async def shutdown_mcp():
    """Close all MCP client sessions."""
    await _mcp_manager.close()


def get_mcp_tools():
    """Return the tool definitions discovered from connected MCP servers."""
    return _mcp_manager.tools


def is_python_code_request(query: str) -> bool:
    """
    Return True when generating or executing Python code is the
    primary requested output, rather than merely discussing Python docs.
    """
    q = query.lower().strip()

    explicit_code_phrases = [
        "write python code",
        "write a python program",
        "write python program",
        "write a python script",
        "write python script",
        "write a python function",
        "write python function",
        "create python code",
        "create a python program",
        "create a python script",
        "generate python code",
        "generate a python program",
        "generate a python script",
        "implement in python",
        "implement this in python",
        "code in python",
        "python code example",
        "python implementation",
        "python program",
        "python script",
        "python function",
        "python class",
        "debug python",
        "modify python code",
        "fix python code",
        "execute python",
        "run python code",
    ]

    if any(phrase in q for phrase in explicit_code_phrases):
        return True

    # Detect requests that explicitly ask for code using Python concepts.
    concepts = [
        "asyncio",
        "taskgroup",
        "coroutine",
        "threading",
        "multiprocessing",
        "pandas",
        "numpy",
        "flask",
        "fastapi",
        "django",
        "pytest",
    ]

    code_actions = [
        "write",
        "create",
        "generate",
        "implement",
        "build",
        "code example",
        "show code",
        "give me code",
        "provide code",
    ]

    has_concept = any(concept in q for concept in concepts)
    has_code_action = any(action in q for action in code_actions)

    return has_concept and has_code_action


def is_calculation_request(query: str) -> bool:
    """Recognize a plain arithmetic expression."""
    q = query.strip()

    if not re.search(r"\d", q):
        return False

    # Do not classify arbitrary prose containing numbers as arithmetic.
    return bool(
        re.fullmatch(r"[\d\s().+\-*/%^]+", q)
    )


def is_simple_conversation(query: str) -> bool:
    """Recognize short greetings and casual messages without matching real questions."""
    q = query.lower().strip()
    q = re.sub(r"[^a-z0-9']+", " ", q)
    q = re.sub(r"\s+", " ", q).strip()

    # Normalize common informal spellings used in chat.
    q = re.sub(r"\bu\b", "you", q)
    q = re.sub(r"\bur\b", "your", q)

    simple_messages = {
        "hi", "hello", "hey", "hey buddy", "hi buddy", "hello buddy",
        "good morning", "good afternoon", "good evening",
        "how are you", "how are you doing", "how are you today",
        "thanks", "thank you", "thanks buddy", "thank you buddy",
        "bye", "goodbye", "see you",
        "hi how are you", "hello how are you", "hey how are you",
        "hi how are you doing", "hello how are you doing",
        "hey how are you doing",
    }
    return q in simple_messages



# Current-information requests stay inside the existing Direct Answer path.
# They do not introduce a new tool label in the frontend.
_CURRENT_INFO_TERMS = (
    "latest", "today", "currently", "current", "right now", "as of now",
    "as of today", "this morning", "tonight", "this week", "this month",
    "recent news", "latest news", "breaking news", "news today",
    "current news", "weather", "forecast", "stock price", "share price",
    "market price", "exchange rate", "currency rate", "live score",
    "today's match", "election results", "latest update", "recent update",
)

_CURRENT_OFFICE_ROLES = (
    "president", "prime minister", "chief minister", "governor", "mayor",
    "ceo", "chairman", "chairperson", "secretary general", "captain",
    "head coach", "leader of",
)


def is_current_information_request(query: str) -> bool:
    """Identify questions whose answers are likely to change over time."""
    q = re.sub(r"\s+", " ", query.lower()).strip()
    if not q:
        return False

    if any(term in q for term in _CURRENT_INFO_TERMS):
        return True

    # Questions about office holders are time-sensitive even when the user
    # does not explicitly say "current" (e.g. "Who is the President of India?").
    asks_who = bool(re.search(r"\b(who is|who's|who currently is|name the)\b", q))
    mentions_role = any(role in q for role in _CURRENT_OFFICE_ROLES)
    if asks_who and mentions_role:
        return True

    # Common phrasing where the role comes before the country/company.
    if re.search(
        r"\b(president|prime minister|chief minister|ceo|chairman|mayor)\b.{0,60}\b(of|in|at)\b",
        q,
    ) and any(word in q for word in ("who", "name", "current", "latest")):
        return True

    return False


def _search_web_sync(query: str, max_results: int = 5):
    """Run a DuckDuckGo text search and normalize its results."""
    from ddgs import DDGS

    raw_results = DDGS(timeout=12).text(query, max_results=max_results)
    normalized = []

    for item in raw_results or []:
        title = str(item.get("title") or "").strip()
        url = str(item.get("href") or item.get("url") or "").strip()
        snippet = str(item.get("body") or item.get("snippet") or "").strip()
        parsed = urlparse(url)

        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            continue
        if not title and not snippet:
            continue

        normalized.append({"title": title or url, "url": url, "snippet": snippet})

    return normalized


async def search_current_information(query: str, max_results: int = 5):
    """Perform live search without blocking FastAPI's event loop."""
    return await asyncio.to_thread(_search_web_sync, query, max_results)

def is_document_request(query: str) -> bool:
    """
    Identify requests that should use document retrieval rather
    than relying on the model's general knowledge.
    """
    q = query.lower().strip()

    document_phrases = [
        "according to the document",
        "according to the documentation",
        "according to the standard",
        "according to the handbook",
        "according to the specification",
        "according to the framework",
        "what does the document say",
        "what does the documentation say",
        "what does the standard say",
        "what does the handbook say",
        "what does the framework say",
        "in the document",
        "in the documentation",
        "in the handbook",
        "in the standard",
        "from the document",
        "from the documentation",
        "look up",
        "lookup",
        "search the documents",
        "search the documentation",
        "find in the document",
        "document citation",
        "cite the document",
        "with citations",
        "with a citation",
        "cite your sources",
        "n ist sp 800-145",
        "nist sp 800-145",
        "nist special publication 800-145",
        "aws well-architected",
        "well-architected framework",
        "technical handbook",
        "technical document",
        "technical documentation",
    ]

    if any(phrase in q for phrase in document_phrases):
        return True

    # Known document topics in this project should prefer RAG.
    known_document_topics = [
        "asyncio.taskgroup",
        "asyncio taskgroup",
        "python reference documentation",
        "python documentation",
        "python reference",
        "aws framework",
        "aws pillars",
        "six pillars",
        "6 pillars",
        "cloud computing characteristics",
        "on-demand self-service",
    ]

    if any(topic in q for topic in known_document_topics):
        return True

    # Technical standards and publication identifiers are strong
    # signals that the user expects a source-based answer.
    if re.search(r"\bnist\s+sp\s+\d", q):
        return True

    if re.search(r"\bsp\s+800-\d+", q):
        return True

    return False


def _history_messages(history):
    """Normalize recent chat history for Ollama."""
    messages = []

    if not isinstance(history, list):
        return messages

    for item in history[-6:]:
        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content", "")

        if role in ("user", "assistant") and content:
            messages.append({
                "role": role,
                "content": str(content),
            })

    return messages


def _fallback_plan(query: str):
    """Choose a safe tool if the router response is invalid."""
    if is_python_code_request(query):
        return {
            "tool": "python",
            "input": query,
            "reason": "The requested output is Python code.",
        }

    if is_document_request(query):
        return {
            "tool": "vector_search",
            "input": query,
            "reason": "Document-specific request requires retrieval.",
        }

    if is_calculation_request(query):
        return {
            "tool": "calculator",
            "input": query,
            "reason": "The request is a numeric expression.",
        }

    if is_simple_conversation(query):
        return {
            "tool": "direct",
            "input": query,
            "reason": "Simple conversational request.",
        }

    # A technical assistant should prefer retrieval when the router
    # fails to return valid JSON for an ambiguous technical question.
    return {
        "tool": "vector_search",
        "input": query,
        "reason": "Safe fallback to document retrieval.",
    }


def route(query: str, history=None):
    """
    Select the correct tool before generating the answer.

    Priority:
    1. Explicit Python code requests
    2. Document-specific requests
    3. Plain arithmetic
    4. Simple conversation
    5. LLM router
    """
    query = query.strip()

    if not query:
        return {
            "tool": "direct",
            "input": query,
            "reason": "Empty request.",
        }

    # Deterministic rules take precedence over LLM classification.
    if is_python_code_request(query):
        return {
            "tool": "python",
            "input": query,
            "reason": "Python code is the primary requested output.",
        }

    if is_document_request(query):
        return {
            "tool": "vector_search",
            "input": query,
            "reason": "The request requires technical-document retrieval.",
        }

    if is_calculation_request(query):
        return {
            "tool": "calculator",
            "input": query,
            "reason": "The request is an arithmetic expression.",
        }

    if is_simple_conversation(query):
        return {
            "tool": "direct",
            "input": query,
            "reason": "Simple conversational request.",
        }

    if is_current_information_request(query):
        return {
            "tool": "direct",
            "input": query,
            "reason": "Current information will be retrieved internally for Direct Answer.",
        }

    # Use the MongoDB-managed router prompt for remaining requests.
    try:
        client = _client()
        messages = [
            {
                "role": "system",
                "content": _router_system(),
            }
        ]

        # Route the current request independently. Previous turns can contain
        # unrelated tool outputs and must not bias the tool classification.
        messages.append({
            "role": "user",
            "content": query,
        })

        response = client.chat(
            model=OLLAMA_MODEL,
            messages=messages,
            options={"temperature": 0},
        )

        content = response["message"]["content"].strip()

        # Prefer JSON objects enclosed in a code fence or returned alone.
        content = re.sub(
            r"^\s*```(?:json)?\s*|\s*```\s*$",
            "",
            content,
            flags=re.IGNORECASE,
        ).strip()

        match = re.search(r"\{.*\}", content, re.DOTALL)

        if match:
            data = json.loads(match.group(0))
            selected = data.get("tool")

            if selected in TOOL_LABELS:
                # Never allow a model-selected Direct Answer to bypass
                # a known document-retrieval requirement.
                if is_document_request(query):
                    selected = "vector_search"

                return {
                    "tool": selected,
                    "input": data.get("input") or query,
                    "reason": (
                        data.get("reason")
                        or "Selected by the routing agent."
                    ),
                }

    except Exception as exc:
        # Routing failures should not silently turn technical questions
        # into unsupported direct answers.
        fallback = _fallback_plan(query)
        fallback["reason"] = (
            f"{fallback['reason']} Router error: {type(exc).__name__}."
        )
        return fallback

    return _fallback_plan(query)


def _structured_result(result):
    """Read structured MCP output across SDK naming conventions."""
    value = getattr(result, "structured_content", None)

    if value is None:
        value = getattr(result, "structuredContent", None)

    return value


def _text_result(result):
    """Extract text content from an MCP tool response."""
    parts = []

    for item in getattr(result, "content", []) or []:
        text = getattr(item, "text", None)

        if text:
            parts.append(text)

    return "\n".join(parts).strip()


def _normalize_rag_result(result):
    """Normalize structured or text-based RAG results."""
    data = _structured_result(result)

    if isinstance(data, dict):
        rows = data.get("results", [])

        if isinstance(rows, list):
            return (
                [row for row in rows if isinstance(row, dict)],
                data.get("message"),
            )

    text = _text_result(result)

    if text:
        try:
            parsed = json.loads(text)

            if isinstance(parsed, dict):
                rows = parsed.get("results", [])

                if isinstance(rows, list):
                    return (
                        [row for row in rows if isinstance(row, dict)],
                        parsed.get("message"),
                    )

        except json.JSONDecodeError:
            pass

    return [], None


def _citation_from_row(row):
    """Build a citation from retrieved metadata."""
    try:
        page = int(row.get("page_number") or 0)
    except (TypeError, ValueError):
        page = 0

    return {
        "document": str(row.get("source_doc") or ""),
        "page": page,
        "section": row.get("section_heading") or None,
    }



def _extract_python_code(model_text: str) -> str:
    """Extract executable Python from a model response and remove Markdown fences."""
    text = str(model_text or "").strip()
    fenced = re.findall(
        r"```(?:python|py)?\s*(.*?)```",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if fenced:
        # Prefer the largest code block; it is usually the complete solution.
        text = max(fenced, key=len).strip()
    else:
        # Also handle a single unfenced response, while removing a leading
        # language label sometimes emitted by smaller local models.
        text = re.sub(r"^\s*(?:python|py)\s*[:\n]\s*", "", text, flags=re.IGNORECASE)

    # Remove accidental surrounding Markdown fence remnants.
    text = re.sub(r"^\s*```(?:python|py)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```\s*$", "", text)
    text = text.strip()

    if not text:
        raise ValueError("The code generator returned an empty Python response.")

    # Parsing here prevents explanatory prose or malformed output reaching MCP.
    ast.parse(text, mode="exec")
    return text


def _generate_python_code(query: str, previous_code: str = "", error: str = "") -> str:
    """Ask the configured LLM for executable Python only; never execute the raw user request."""
    client = _client()
    system_prompt = (
        "You are a Python code generator for a restricted Python interpreter. "
        "Return ONLY executable Python code. Do not include Markdown fences, "
        "explanations, headings, or natural-language text. Use simple, readable "
        "code and print the requested result so it appears in stdout. "
        "Do not use imports, define functions or classes, use context managers, "
        "or access files, networks, environment variables, or operating-system "
        "resources. Use only basic Python built-ins and the math module if needed. "
        "For filtering integers from mixed values, remember that bool is a subclass "
        "of int and exclude booleans when appropriate."
    )

    user_prompt = f"Write Python code to accomplish this request:\n{query}"
    if previous_code or error:
        user_prompt += (
            "\n\nThe previous attempt failed. Correct it and return only the "
            "complete replacement Python code.\n"
            f"Previous code:\n{previous_code}\n"
            f"Execution error:\n{error}"
        )

    response = client.chat(
        model=OLLAMA_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        options={"temperature": 0},
    )
    raw = response["message"]["content"]
    return _extract_python_code(raw)


def _python_tool_payload(result):
    """Normalize Python MCP output into a JSON-safe dictionary."""
    value = _structured_result(result)

    if isinstance(value, dict):
        return value

    text = _text_result(result)
    if text:
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass
        return {"status": "unknown", "stdout": text, "stderr": "", "result": ""}

    return {
        "status": "unknown",
        "stdout": "",
        "stderr": "The Python interpreter returned no readable output.",
        "result": "",
    }


async def answer(query: str, history=None, selected_tool=None):
    """Execute the selected tool and produce the final answer."""

    query = query.strip()

    if selected_tool:
        if selected_tool not in TOOL_LABELS:
            raise ValueError(
                f"Unsupported selected tool: {selected_tool}"
            )

        # Do not let a stale or incorrect frontend selection bypass
        # deterministic routing requirements.
        if is_python_code_request(query):
            tool = "python"
        elif is_document_request(query):
            tool = "vector_search"
        elif is_calculation_request(query):
            tool = "calculator"
        elif is_simple_conversation(query):
            tool = "direct"
        elif is_current_information_request(query):
            tool = "direct"
        else:
            tool = selected_tool

        plan = {
            "tool": tool,
            "input": query,
            "reason": "Tool selected before execution.",
        }
    else:
        plan = route(query, history)

    tool = plan["tool"]
    tool_input = plan.get("input") or query

    if tool not in TOOL_LABELS:
        raise ValueError(f"Unknown tool selected: {tool}")

    steps = [
        f"Agent selected: {TOOL_LABELS[tool]} — "
        f"{plan.get('reason', '')}"
    ]

    citations = []
    context = ""
    prompt = ""

    # ---------------------------------------------------------
    # RAG Search
    # ---------------------------------------------------------
    if tool == "vector_search":
        mcp_name = MCP_TOOL_NAMES["vector_search"]

        result = await _mcp_manager.call_tool(
            mcp_name,
            {
                "query": tool_input,
                "top_k": TOP_K,
            },
        )

        rows, message = _normalize_rag_result(result)

        steps.append(
            f"MCP Client called '{mcp_name}' and retrieved "
            f"{len(rows)} document chunks."
        )

        if message:
            steps.append(str(message))

        # Do not generate unsupported document claims when retrieval
        # returned no usable context.
        if not rows:
            return {
                "answer": (
                    "I couldn't find relevant passages in the indexed "
                    "documents for this question. Please check that the "
                    "required PDF documents have been ingested and indexed, "
                    "then try again."
                ),
                "tool": "vector_search",
                "tool_label": TOOL_LABELS["vector_search"],
                "citations": [],
                "steps": steps,
            }

        citations = [
            _citation_from_row(row)
            for row in rows
        ]

        context = "\n\n".join(
            (
                f"[{row.get('source_doc') or 'Unknown document'}, "
                f"p. {row.get('page_number') or 0}]\n"
                f"{row.get('text') or ''}"
            )
            for row in rows
            if row.get("text")
        )

        if not context.strip():
            return {
                "answer": (
                    "The retrieval tool returned document records, "
                    "but they did not contain usable text. Please check "
                    "the RAG MCP server's result format and indexed data."
                ),
                "tool": "vector_search",
                "tool_label": TOOL_LABELS["vector_search"],
                "citations": [],
                "steps": steps,
            }

        prompt = _prompt("rag_user_template").format(
            query=query,
            context=context,
        )

    # ---------------------------------------------------------
    # Calculator
    # ---------------------------------------------------------
    elif tool == "calculator":
        mcp_name = MCP_TOOL_NAMES["calculator"]

        result = await _mcp_manager.call_tool(
            mcp_name,
            {"expression": tool_input},
        )

        value = _structured_result(result)

        if value is None:
            value = _text_result(result)

        steps.append(
            f"MCP Client called '{mcp_name}' for the numeric expression."
        )

        prompt = _prompt("calculator_user_template").format(
            query=query,
            value=value,
        )

    # ---------------------------------------------------------
    # Python Interpreter
    # ---------------------------------------------------------
    elif tool == "python":
        mcp_name = MCP_TOOL_NAMES["python"]

        # The router input is a natural-language request, not executable code.
        # Generate clean Python first, then send only that code to the MCP tool.
        generated_code = _generate_python_code(query)
        steps.append("Generated executable Python code from the user's request.")

        result = await _mcp_manager.call_tool(
            mcp_name,
            {"code": generated_code},
        )
        execution = _python_tool_payload(result)

        # Allow one automatic correction attempt when the sandbox reports an
        # execution error. Never loop indefinitely.
        if str(execution.get("status", "")).lower() == "error":
            error_text = str(
                execution.get("stderr")
                or execution.get("error")
                or "Python execution failed."
            )
            corrected_code = _generate_python_code(
                query,
                previous_code=generated_code,
                error=error_text,
            )
            if corrected_code != generated_code:
                steps.append("The first execution failed; generated one corrected attempt.")
                result = await _mcp_manager.call_tool(
                    mcp_name,
                    {"code": corrected_code},
                )
                generated_code = corrected_code
                execution = _python_tool_payload(result)

        steps.append(
            f"MCP Client called '{mcp_name}' to execute generated Python code."
        )

        value = json.dumps(
            {
                "status": execution.get("status", "unknown"),
                "stdout": execution.get("stdout", ""),
                "stderr": execution.get("stderr", ""),
                "result": execution.get("result", ""),
                "code": generated_code,
            },
            ensure_ascii=False,
            default=str,
        )

        prompt = _prompt("python_user_template").format(
            query=query,
            value=value,
        )

    # ---------------------------------------------------------
    # Direct Answer
    # ---------------------------------------------------------
    else:
        steps.append("No external tool was required.")

        if is_current_information_request(query):
            steps.append("Direct Answer is checking live web sources internally.")
            try:
                web_results = await search_current_information(query, max_results=5)
            except Exception as exc:
                # Never fabricate a current answer when live search is unavailable.
                steps.append(f"Live web search failed: {type(exc).__name__}.")
                return {
                    "answer": (
                        "I couldn't retrieve live web information right now. "
                        "Please try again in a moment. I haven't used outdated "
                        "model knowledge to guess at the current answer."
                    ),
                    "tool": "direct",
                    "tool_label": TOOL_LABELS["direct"],
                    "citations": [],
                    "steps": steps,
                    "web_search_used": True,
                    "web_sources_count": 0,
                }

            if not web_results:
                steps.append("Live web search returned no usable sources.")
                return {
                    "answer": (
                        "I couldn't find reliable live web sources for that "
                        "question. Please try rephrasing it or try again later."
                    ),
                    "tool": "direct",
                    "tool_label": TOOL_LABELS["direct"],
                    "citations": [],
                    "steps": steps,
                    "web_search_used": True,
                    "web_sources_count": 0,
                }

            source_context = "\n\n".join(
                f"[Source {index}] {item['title']}\n"
                f"URL: {item['url']}\n"
                f"Snippet: {item['snippet']}"
                for index, item in enumerate(web_results, start=1)
            )
            source_links = "\n".join(
                f"- [{item['title']}]({item['url']})"
                for item in web_results
            )
            prompt = (
                f"Question: {query}\n\n"
                "The following information was retrieved from live web search. "
                "Use only these sources for time-sensitive claims. If the "
                "sources do not answer the question, say so clearly. Do not "
                "guess, invent dates, or claim information is current unless "
                "the retrieved sources support it. Include concise inline "
                "source markers such as [Source 1].\n\n"
                f"Live search results:\n{source_context}"
            )
            steps.append(f"Live web search retrieved {len(web_results)} usable sources.")
        else:
            web_results = []
            source_links = ""
            prompt = _prompt("direct_user_template").format(query=query)

    # ---------------------------------------------------------
    # Final answer generation
    # ---------------------------------------------------------
    client = _client()

    messages = [
        {
            "role": "system",
            "content": _answer_system(),
        }
    ]

    # Greetings and short social messages should not inherit old calculations,
    # retrieved passages, or unrelated assistant answers from chat history.
    if not is_simple_conversation(query):
        messages.extend(_history_messages(history))

    messages.append({
        "role": "user",
        "content": prompt,
    })

    response = client.chat(
        model=OLLAMA_MODEL,
        messages=messages,
        options={"temperature": 0.2},
    )

    final_answer = response["message"]["content"].strip()

    web_search_used = bool(tool == "direct" and is_current_information_request(query))
    if web_search_used and source_links:
        final_answer = f"{final_answer}\n\n**Sources:**\n{source_links}"

    # Deduplicate citations by document and page.
    seen = set()
    unique_citations = []

    for citation in citations:
        key = (
            citation["document"],
            citation["page"],
        )

        if key not in seen:
            seen.add(key)
            unique_citations.append(citation)

    return {
        "answer": final_answer,
        "tool": tool,
        "tool_label": TOOL_LABELS[tool],
        "citations": unique_citations,
        "steps": steps,
        "web_search_used": web_search_used,
        "web_sources_count": len(web_results) if web_search_used else 0,
    }
