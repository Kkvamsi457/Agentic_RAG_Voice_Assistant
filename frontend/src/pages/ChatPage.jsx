import React, { useEffect, useMemo, useRef, useState } from "react";
import { API, authenticatedFetch } from "../services/apiClient.js";
import { transcribeAudio, requestSpeech } from "../services/voiceService.js";
import {
  HISTORY_KEY,
  ACTIVE_CHAT_KEY,
  NEW_CHAT_STATE,
} from "../utils/constants.js";
import { makeId, loadHistory, titleFrom } from "../utils/formatters.js";
import { isAdminUser } from "../utils/permissions.js";
import { useChatHistory } from "../hooks/useChatHistory.js";
import Sidebar from "../components/layout/Sidebar.jsx";
import ChatWindow from "../components/chat/ChatWindow.jsx";
import ChatInput from "../components/chat/ChatInput.jsx";
import Header from "../components/layout/Header.jsx";
import MainLayout from "../components/layout/MainLayout.jsx";

function ChatApp({
  user,
  onPromptsClick,
  onUsersClick,
  onRolesClick,
  onAuditLogsClick,
  onErrorLogsClick,
  profileOpen,
  onProfileToggle,
  onLogout,
}) {
  // Keep browser history separate for each signed-in account.
  const accountKey = String(user?.username || "guest")
    .trim()
    .toLowerCase();
  const historyKey = `${HISTORY_KEY}:${accountKey}`;
  const activeChatKey = `${ACTIVE_CHAT_KEY}:${accountKey}`;
  const [history, setHistory] = useChatHistory(historyKey);

  const [activeId, setActiveId] = useState(() => {
    try {
      const saved = localStorage.getItem(activeChatKey);

      if (saved === NEW_CHAT_STATE) return null;

      if (saved) return saved;

      // First-ever load: preserve the previous default behavior and open

      // the first saved conversation. Once New Chat is clicked, the explicit

      // NEW_CHAT_STATE value prevents this fallback on refresh.

      const existingHistory = loadHistory();

      return existingHistory[0]?.id || null;
    } catch {
      return null;
    }
  });

  const [input, setInput] = useState("");
  const [pendingVoiceMeta, setPendingVoiceMeta] = useState(null);
  const [recording, setRecording] = useState(false);
  const [voiceError, setVoiceError] = useState("");
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  const audioFileRef = useRef(null);
  const recognitionRef = useRef(null);
  const recognitionFinalRef = useRef("");
  const recognitionInterimRef = useRef("");
  const recognitionStopRequestedRef = useRef(false);
  const voiceStartedAtRef = useRef(0);
  const sendRef = useRef(null);

  const [busy, setBusy] = useState(false);

  const [historyLoaded, setHistoryLoaded] = useState(false);

  const sessionLoadRequest = useRef(0);

  const [workingLabel, setWorkingLabel] = useState(
    "Agent is deciding which tool to use...",
  );

  const [sidebarOpen, setSidebarOpen] = useState(true);

  const [menuId, setMenuId] = useState(null);

  const [renamingId, setRenamingId] = useState(null);

  const [renameValue, setRenameValue] = useState("");

  const chatRef = useRef(null);

  const activeChat = useMemo(
    () => history.find((chat) => chat.id === activeId) || null,

    [history, activeId],
  );

  const messages = activeChat?.messages || [];
  const latestAssistantMessage = [...messages]
    .reverse()
    .find((message) => message.role === "assistant");
  const latestAssistantAnswer =
    latestAssistantMessage?.answer || latestAssistantMessage?.content || "";

  // MongoDB is the source of truth for chat history. localStorage only remembers
  // which server-side session the user last opened.
  useEffect(() => {
    let cancelled = false;

    const loadServerSessions = async () => {
      setHistoryLoaded(false);
      const token = localStorage.getItem("atlas_access_token") || "";

      try {
        const response = await authenticatedFetch(
          `${API}/api/chat/sessions?limit=100&offset=0`,
          {
            headers: { Authorization: `Bearer ${token}` },
          },
        );
        const data = await response.json();
        if (!response.ok)
          throw new Error(data.detail || "Unable to load chat history");

        if (cancelled) return;

        const sessions = (data.items || []).map((session) => ({
          id: session.session_id || session.id,
          session_id: session.session_id || session.id,
          title: session.title || "New chat",
          messages: [],
          createdAt: session.created_at
            ? new Date(session.created_at).getTime()
            : Date.now(),
          updatedAt: session.updated_at
            ? new Date(session.updated_at).getTime()
            : Date.now(),
          message_count: session.message_count || 0,
        }));

        setHistory(sessions);

        let savedActive = null;
        try {
          savedActive = localStorage.getItem(activeChatKey);
        } catch {}

        if (savedActive === NEW_CHAT_STATE) {
          setActiveId(null);
        } else if (
          savedActive &&
          sessions.some((item) => item.id === savedActive)
        ) {
          setActiveId(savedActive);
        } else {
          setActiveId(sessions[0]?.id || null);
        }
      } catch (error) {
        console.error("Chat history loading failed:", error);
        // Keep the locally cached view available if the API is temporarily offline.
      } finally {
        if (!cancelled) setHistoryLoaded(true);
      }
    };

    loadServerSessions();
    return () => {
      cancelled = true;
    };
  }, [activeChatKey, accountKey]);

  // Persist the selected server session ID (or explicit New Chat state).
  useEffect(() => {
    try {
      localStorage.setItem(activeChatKey, activeId || NEW_CHAT_STATE);
    } catch {}
  }, [activeId, activeChatKey]);

  // Whenever a persisted session is selected, load its complete conversation
  // from the single chat_history collection through the backend API.
  useEffect(() => {
    if (!historyLoaded || !activeId || String(activeId).startsWith("local-"))
      return;

    const requestId = ++sessionLoadRequest.current;
    let cancelled = false;

    const loadSelectedSession = async () => {
      try {
        const response = await authenticatedFetch(
          `${API}/api/chat/sessions/${encodeURIComponent(activeId)}`,
          {
            headers: {
              Authorization: `Bearer ${localStorage.getItem("atlas_access_token") || ""}`,
            },
          },
        );
        const data = await response.json();
        if (!response.ok)
          throw new Error(data.detail || "Unable to load conversation");
        if (cancelled || requestId !== sessionLoadRequest.current) return;

        const loadedMessages = (data.messages || []).map((message) => ({
          ...message,
          id: message.id || message.message_id || makeId(),
        }));

        setHistory((prev) =>
          prev.map((chat) =>
            chat.id === activeId
              ? {
                  ...chat,
                  title: data.session?.title || chat.title,
                  session_id: activeId,
                  messages: loadedMessages,
                  updatedAt: data.session?.updated_at
                    ? new Date(data.session.updated_at).getTime()
                    : chat.updatedAt,
                }
              : chat,
          ),
        );
      } catch (error) {
        console.error("Unable to load selected conversation:", error);
      }
    };

    loadSelectedSession();
    return () => {
      cancelled = true;
    };
  }, [activeId, historyLoaded]);

  // If a previously selected chat was removed outside this component, recover

  // gracefully. Do not select the first chat when the persisted state is New Chat.

  useEffect(() => {
    if (!activeId) return;

    const exists = history.some((chat) => chat.id === activeId);

    if (!exists) {
      setActiveId(null);
    }
  }, [history, activeId]);

  useEffect(() => {
    const el = chatRef.current;

    if (!el) return;

    // A new/empty chat must always start at the top of the landing page.

    // Existing conversations continue to auto-scroll to the newest message.

    if (messages.length === 0) {
      el.scrollTop = 0;
    } else {
      el.scrollTop = el.scrollHeight;
    }
  }, [messages.length, busy, activeId]);

  const createChat = () => {
    // IMPORTANT: activeId=null is the explicit New Chat state.

    // We intentionally do not create an empty chat object in history.

    // A chat is created only when the user sends the first message.

    setActiveId(null);

    setInput("");
    setPendingVoiceMeta(null);

    setBusy(false);
    setWorkingLabel("");

    setMenuId(null);

    setRenamingId(null);

    // Cancel any pending browser scroll and force the empty/new-chat

    // landing view to the top.

    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        if (chatRef.current) {
          chatRef.current.scrollTo({ top: 0, left: 0, behavior: "auto" });
        }
      });
    });

    if (window.innerWidth < 900) setSidebarOpen(false);
  };

  const updateActiveMessages = (nextMessages) => {
    if (!activeId) return;

    setHistory((prev) =>
      prev.map((chat) =>
        chat.id === activeId
          ? { ...chat, messages: nextMessages, updatedAt: Date.now() }
          : chat,
      ),
    );
  };

  const send = async (text = input, voiceMeta = null) => {
    text = text.trim();

    if (!text || busy) return;

    // A transcribed voice message is reviewed in the composer first. When the
    // user clicks Send, attach its metadata to this request exactly once.
    const messageVoiceMeta = voiceMeta || pendingVoiceMeta;
    setPendingVoiceMeta(null);

    let chatId = activeId;

    let baseMessages = messages;

    if (!chatId) {
      // This is only a temporary UI key. The backend creates the real session
      // ID on the first /api/chat request and returns it in data.session_id.
      chatId = `local-${makeId()}`;

      baseMessages = [];

      const newChat = {
        id: chatId,

        title: titleFrom(text),

        messages: [],

        createdAt: Date.now(),

        updatedAt: Date.now(),
      };

      setHistory((prev) => [newChat, ...prev]);

      setActiveId(chatId);

      try {
        localStorage.setItem(activeChatKey, chatId);
      } catch {}
    } else if (messages.length === 0) {
      setHistory((prev) =>
        prev.map((chat) =>
          chat.id === chatId
            ? { ...chat, title: titleFrom(text), updatedAt: Date.now() }
            : chat,
        ),
      );
    }

    const userMessage = { role: "user", content: text, id: makeId() };

    const nextMessages = [...baseMessages, userMessage];

    setHistory((prev) =>
      prev.map((chat) =>
        chat.id === chatId
          ? { ...chat, messages: nextMessages, updatedAt: Date.now() }
          : chat,
      ),
    );

    setInput("");

    setWorkingLabel("Agent is deciding which tool to use...");
    setBusy(true);

    // Let React paint the routing status before starting the network request.
    // Without this pause, fast responses can skip the first status visually.
    await new Promise((resolve) => window.setTimeout(resolve, 350));

    setMenuId(null);

    const apiHistory = baseMessages.map((m) => ({
      role: m.role,

      content: m.content || m.answer || "",
    }));

    try {
      const routeResponse = await authenticatedFetch(`${API}/api/route`, {
        method: "POST",

        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${localStorage.getItem("atlas_access_token") || ""}`,
        },

        body: JSON.stringify({ message: text, history: apiHistory }),
      });

      const plan = await routeResponse.json();

      if (!routeResponse.ok) throw new Error(plan.detail || "Routing failed");

      const selectedTool = plan.tool;

      const normalizedTool = String(selectedTool || "direct").toLowerCase();
      const workingLabels = {
        vector_search: "Using RAG tool...",
        rag: "Using RAG tool...",
        rag_search: "Using RAG tool...",
        python: "Using Python interpreter tool...",
        python_interpreter: "Using Python interpreter tool...",
        calculator: "Using calculator tool...",
        direct: "Direct answer...",
        direct_answer: "Direct answer...",
      };
      const selectedWorkingLabel =
        workingLabels[normalizedTool] ||
        (String(plan.tool_label || "")
          .toLowerCase()
          .includes("python")
          ? "Using Python interpreter tool..."
          : String(plan.tool_label || "")
                .toLowerCase()
                .includes("calc")
            ? "Using calculator tool..."
            : String(plan.tool_label || "")
                  .toLowerCase()
                  .includes("rag") ||
                String(plan.tool_label || "")
                  .toLowerCase()
                  .includes("search")
              ? "Using RAG tool..."
              : "Direct answer...");

      setWorkingLabel(selectedWorkingLabel);

      // Keep the selected-tool status visible long enough to be painted before
      // the answer request begins, even when the backend responds very quickly.
      await new Promise((resolve) => window.setTimeout(resolve, 500));

      const response = await authenticatedFetch(`${API}/api/chat`, {
        method: "POST",

        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${localStorage.getItem("atlas_access_token") || ""}`,
        },

        body: JSON.stringify({
          message: text,

          history: apiHistory,

          selected_tool: plan.tool,

          // Reuse the same MongoDB session ID for every message after the
          // first. The first message intentionally omits it so the backend
          // creates one session and returns its permanent ID.
          session_id: chatId.startsWith("local-") ? null : chatId,
          input_mode: messageVoiceMeta ? "voice" : "text",
          stt_metadata: messageVoiceMeta || null,
        }),
      });

      const data = await response.json();

      if (!response.ok) throw new Error(data.detail || "Request failed");

      const assistantMessage = {
        role: "assistant",
        ...data,
        content: data.content || data.answer || "",
        id: makeId(),
      };

      const persistedSessionId = data.session_id || chatId;

      // Replace the temporary browser ID with the real MongoDB session ID.
      // All later questions will now send this exact same session_id.
      setHistory((prev) =>
        prev.map((chat) =>
          chat.id === chatId
            ? {
                ...chat,
                id: persistedSessionId,
                session_id: persistedSessionId,
                title: data.title || chat.title,
                messages: [...chat.messages, assistantMessage],
                updatedAt: Date.now(),
              }
            : chat,
        ),
      );

      if (persistedSessionId !== chatId) {
        setActiveId(persistedSessionId);
        try {
          localStorage.setItem(activeChatKey, persistedSessionId);
        } catch {}
      }
      // Only voice-originated questions receive automatic audio. Typed/text
      // questions remain text-only. The backend suitability filter decides
      // whether this voice answer is concise and suitable for speech.
      const answerText = String(data.answer || data.content || "").trim();
      const isVoiceQuestion = messageVoiceMeta?.input_mode === "voice";
      if (isVoiceQuestion && answerText) {
        requestSpeech(answerText, authenticatedFetch, false).catch(
          (speechError) => {
            console.warn(
              "Automatic voice-answer playback unavailable:",
              speechError,
            );
            setVoiceError(
              speechError.message ||
                "The answer was generated, but automatic speech playback failed.",
            );
          },
        );
      }
    } catch (error) {
      const errorMessage = {
        role: "assistant",

        content: `Something went wrong: ${error.message}`,

        tool: "direct",

        tool_label: "Direct Answer",

        citations: [],

        steps: [],

        id: makeId(),
      };

      setHistory((prev) =>
        prev.map((chat) =>
          chat.id === chatId
            ? {
                ...chat,

                messages: [...chat.messages, errorMessage],

                updatedAt: Date.now(),
              }
            : chat,
        ),
      );
    } finally {
      // Always clear both pieces of UI state after routing/chat succeeds or
      // fails, so an old tool label cannot remain under the final answer.
      setBusy(false);
      setWorkingLabel("");
    }
  };

  const deleteChat = async (id) => {
    try {
      if (!String(id).startsWith("local-")) {
        const response = await authenticatedFetch(
          `${API}/api/chat/sessions/${encodeURIComponent(id)}`,
          {
            method: "DELETE",
            headers: {
              Authorization: `Bearer ${localStorage.getItem("atlas_access_token") || ""}`,
            },
          },
        );
        const data = await response.json().catch(() => ({}));
        if (!response.ok)
          throw new Error(data.detail || "Unable to delete chat");
      }

      const remaining = history.filter((chat) => chat.id !== id);
      setHistory(remaining);
      setMenuId(null);

      if (activeId === id) {
        const nextId = remaining[0]?.id || null;
        setActiveId(nextId);
        try {
          localStorage.setItem(activeChatKey, nextId || NEW_CHAT_STATE);
        } catch {}
      }
    } catch (error) {
      window.alert(error.message);
    }
  };

  const clearAll = async () => {
    if (!history.length) return;

    if (!window.confirm("Clear all chat history? This cannot be undone."))
      return;

    try {
      const token = localStorage.getItem("atlas_access_token") || "";
      const persisted = history.filter(
        (chat) => !String(chat.id).startsWith("local-"),
      );

      const results = await Promise.all(
        persisted.map((chat) =>
          authenticatedFetch(
            `${API}/api/chat/sessions/${encodeURIComponent(chat.id)}`,
            {
              method: "DELETE",
              headers: { Authorization: `Bearer ${token}` },
            },
          ),
        ),
      );

      const failed = results.find((response) => !response.ok);
      if (failed) throw new Error("Some conversations could not be deleted.");

      setHistory([]);
      setActiveId(null);
      try {
        localStorage.setItem(activeChatKey, NEW_CHAT_STATE);
      } catch {}
      setMenuId(null);
    } catch (error) {
      window.alert(error.message);
    }
  };

  const startRename = (chat) => {
    setRenamingId(chat.id);

    setRenameValue(chat.title);

    setMenuId(null);
  };

  const saveRename = async () => {
    if (!renamingId) return;

    const value = renameValue.trim();

    if (value) {
      try {
        if (!String(renamingId).startsWith("local-")) {
          const response = await authenticatedFetch(
            `${API}/api/chat/sessions/${encodeURIComponent(renamingId)}`,
            {
              method: "PATCH",
              headers: {
                "Content-Type": "application/json",
                Authorization: `Bearer ${localStorage.getItem("atlas_access_token") || ""}`,
              },
              body: JSON.stringify({ title: value }),
            },
          );
          const data = await response.json().catch(() => ({}));
          if (!response.ok)
            throw new Error(data.detail || "Unable to rename chat");
        }

        setHistory((prev) =>
          prev.map((chat) =>
            chat.id === renamingId
              ? { ...chat, title: value, updatedAt: Date.now() }
              : chat,
          ),
        );
      } catch (error) {
        window.alert(error.message);
      }
    }

    setRenamingId(null);
  };

  // The speaker button is an explicit "read this aloud" override. It can read
  // the latest answer even when automatic suitability filtering would skip it.
  const replayLatestAnswer = () => {
    const text = String(latestAssistantAnswer || "").trim();
    if (!text) return;

    setVoiceError("");
    requestSpeech(text, authenticatedFetch, true).catch((speechError) => {
      console.warn("Answer replay failed:", speechError);
      setVoiceError(
        speechError.message || "Unable to replay the assistant's answer.",
      );
    });
  };
  const transcribeBlob = async (
    blob,
    filename = "recording.webm",
    language = "auto",
    autoSend = false,
  ) => {
    setVoiceError("");
    try {
      const result = await transcribeAudio(
        blob,
        filename,
        authenticatedFetch,
        language,
      );
      const transcript = String(result?.transcript || "").trim();

      if (!transcript) {
        setVoiceError("No speech was detected. Please try again.");
        return;
      }

      const metadata = {
        ...result,
        transcript,
        input_mode: "voice",
        stt_provider: result?.stt_provider || "local_faster_whisper",
      };

      setInput(transcript);
      setPendingVoiceMeta(metadata);

      if (autoSend) {
        setPendingVoiceMeta(null);
        sendRef.current?.(transcript, metadata);
      }
    } catch (error) {
      setVoiceError(error.message || "Voice input failed");
    }
  };

  const toggleRecording = async () => {
    setVoiceError("");

    // Prefer browser streaming recognition: interim results appear while the
    // user is speaking, rather than waiting for a complete audio upload.
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    if (recording && recognitionRef.current) {
      recognitionStopRequestedRef.current = true;
      recognitionRef.current.stop();
      return;
    }

    if (recording && mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
      setRecording(false);
      return;
    }

    if (SpeechRecognition) {
      try {
        const recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.maxAlternatives = 1;
        // Browser/OS locale is used internally; no language selector is shown.
        recognition.lang = (navigator.language || "en-IN").replace("_", "-");

        recognitionFinalRef.current = "";
        recognitionInterimRef.current = "";
        recognitionStopRequestedRef.current = false;
        voiceStartedAtRef.current = Date.now();
        recognitionRef.current = recognition;

        recognition.onstart = () => {
          setRecording(true);
          setVoiceError("");
        };

        recognition.onresult = (event) => {
          let finalText = recognitionFinalRef.current;
          let interimText = "";

          for (
            let index = event.resultIndex;
            index < event.results.length;
            index += 1
          ) {
            const result = event.results[index];
            const value = result?.[0]?.transcript || "";
            if (result.isFinal) {
              finalText += `${value} `;
            } else {
              interimText += value;
            }
          }

          recognitionFinalRef.current = finalText;
          recognitionInterimRef.current = interimText;
          const visibleText = `${finalText}${interimText}`.trim();
          if (visibleText) setInput(visibleText);
        };

        recognition.onerror = (event) => {
          if (event.error !== "no-speech" && event.error !== "aborted") {
            recognitionStopRequestedRef.current = true;
            setRecording(false);
            setVoiceError(
              event.error === "not-allowed"
                ? "Microphone permission was denied. Allow microphone access in your browser."
                : `Live speech recognition error: ${event.error}. You can upload an audio file instead.`,
            );
          }
        };

        recognition.onend = () => {
          // Some browsers end a recognition segment after a pause. Restart it
          // while the user is still recording so speech remains continuous.
          if (!recognitionStopRequestedRef.current) {
            try {
              window.setTimeout(() => {
                if (
                  recognitionRef.current === recognition &&
                  !recognitionStopRequestedRef.current
                ) {
                  try {
                    recognition.start();
                  } catch {}
                }
              }, 250);
            } catch {}
            return;
          }

          setRecording(false);
          recognitionRef.current = null;

          const transcript = recognitionFinalRef.current.trim();
          recognitionInterimRef.current = "";

          if (!transcript) {
            setVoiceError("No speech was detected. Please try again.");
            return;
          }

          const metadata = {
            transcript,
            input_mode: "voice",
            status: "success",
            language: recognition.lang,
            requested_language: "browser_auto",
            duration_sec: Math.max(
              0,
              (Date.now() - voiceStartedAtRef.current) / 1000,
            ),
            model: "browser_speech_recognition",
            stt_provider: "web_speech_api",
          };

          setInput(transcript);
          setPendingVoiceMeta(null);
          // Submit the recognized utterance automatically; the assistant will
          // answer in speech because this request carries voice metadata.
          sendRef.current?.(transcript, metadata);
        };

        recognition.start();
        return;
      } catch (error) {
        recognitionRef.current = null;
        setVoiceError(
          "Live transcription could not start. Switching to audio recording.",
        );
      }
    }

    // Fallback for browsers without Web Speech API support.
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      mediaRecorderRef.current = recorder;
      audioChunksRef.current = [];
      recorder.ondataavailable = (event) => {
        if (event.data.size) audioChunksRef.current.push(event.data);
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());
        const blob = new Blob(audioChunksRef.current, {
          type: recorder.mimeType || "audio/webm",
        });
        mediaRecorderRef.current = null;
        await transcribeBlob(blob, "recording.webm", "auto", true);
      };
      recorder.start(250);
      setRecording(true);
    } catch (error) {
      setRecording(false);
      setVoiceError(
        "Microphone access is unavailable. Check browser permissions or upload an audio file.",
      );
    }
  };

  // Keep the latest send handler available to native speech-recognition events.
  sendRef.current = send;

  return (
    <MainLayout
      sidebar={
        <Sidebar
          sidebarOpen={sidebarOpen}
          setSidebarOpen={setSidebarOpen}
          history={history}
          activeId={activeId}
          setActiveId={setActiveId}
          activeChatKey={activeChatKey}
          createChat={createChat}
          menuId={menuId}
          setMenuId={setMenuId}
          renamingId={renamingId}
          setRenamingId={setRenamingId}
          renameValue={renameValue}
          setRenameValue={setRenameValue}
          saveRename={saveRename}
          startRename={startRename}
          deleteChat={deleteChat}
          clearAll={clearAll}
        />
      }
      overlay={
        sidebarOpen && (
          <div
            className="mobile-overlay"
            onClick={() => setSidebarOpen(false)}
          />
        )
      }
      header={
        <Header
          sidebarOpen={sidebarOpen}
          setSidebarOpen={setSidebarOpen}
          user={user}
          onUsersClick={onUsersClick}
          onRolesClick={onRolesClick}
          onPromptsClick={onPromptsClick}
          onAuditLogsClick={onAuditLogsClick}
          onErrorLogsClick={onErrorLogsClick}
          profileOpen={profileOpen}
          onProfileToggle={onProfileToggle}
          onLogout={onLogout}
        />
      }
      content={
        <ChatWindow
          chatRef={chatRef}
          messages={messages}
          busy={busy}
          workingLabel={workingLabel}
          send={send}
        />
      }
      composer={
        <ChatInput
          input={input}
          setInput={(value) => {
            setInput(value);
            if (value !== pendingVoiceMeta?.transcript)
              setPendingVoiceMeta(null);
          }}
          busy={busy}
          send={send}
          recording={recording}
          toggleRecording={toggleRecording}
          audioFileRef={audioFileRef}
          transcribeBlob={transcribeBlob}
          replayLatestAnswer={replayLatestAnswer}
          hasLatestAnswer={Boolean(String(latestAssistantAnswer || "").trim())}
          voiceError={voiceError}
        />
      }
    />
  );
}

export default ChatApp;
