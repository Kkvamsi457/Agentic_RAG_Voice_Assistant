import React, { useState } from "react";
import { Bot, Check, Copy, FileText, Search, Calculator, Code2, Sparkles, ChevronRight } from "lucide-react";
import { toolMeta } from "../../utils/constants.js";

function Message({ message }) {
  if (message.role === "user") {
    return (
      <div className="message-row user-message-row">
        <div className="user-bubble">{message.content}</div>
      </div>
    );
  }

  const meta = toolMeta[message.tool] || toolMeta.direct;

  const Icon = meta.icon;

  const answer = message.answer || message.content || "";

  return (
    <div className="message-row assistant-row">
      <div className="assistant-avatar">
        <Bot size={17} />
      </div>

      <div className="assistant-content">
        <div className={`tool-chip ${meta.className}`}>
          <Icon size={14} />

          <span>{message.tool_label || meta.label}</span>

          <span className="tool-check">
            <Check size={11} />
          </span>
        </div>

        <div className="route-line">
          <span className="route-agent">Agent</span>

          <span>→</span>

          <strong>{message.tool_label || meta.label}</strong>

          <span>→</span>

          <span>Answer</span>
        </div>

        {message.steps?.map((step, index) => (
          <div className="step" key={index}>
            ✓ {step}
          </div>
        ))}

        <div className="answer-card">
          <RichAnswer text={answer} />

          <div className="answer-actions">
            <CopyButton text={answer} />
          </div>
        </div>

        {message.citations?.length > 0 && (
          <div className="citations">
            <div className="citations-title">
              <FileText size={13} /> Sources
            </div>

            <div className="citation-list">
              {message.citations.map((citation, index) => (
                <div
                  className="citation"
                  key={`${citation.document}-${citation.page}-${index}`}
                >
                  <FileText size={13} />

                  <span>{citation.document}</span>

                  <b>p. {citation.page}</b>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function CopyButton({ text }) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);

      setCopied(true);

      setTimeout(() => setCopied(false), 1600);
    } catch {
      setCopied(false);
    }
  };

  return (
    <button className="copy-answer" onClick={copy} title="Copy answer">
      {copied ? <Check size={14} /> : <Copy size={14} />}

      <span>{copied ? "Copied" : "Copy"}</span>
    </button>
  );
}

function RichAnswer({ text }) {
  const parts = text.split(/(```[\s\S]\\\*?```)/g);

  return (
    <div className="rich-answer">
      {parts.map((part, index) => {
        if (!part.startsWith("```")) {
          return <TextBlock key={index} text={part} />;
        }

        const lines = part

          .replace(/^```/, "")

          .replace(/```$/, "")

          .replace(/^\n/, "")

          .split("\n");

        const language = lines[0]?.trim() || "code";

        const code = lines.slice(1).join("\n");

        return <CodeBlock key={index} language={language} code={code} />;
      })}
    </div>
  );
}

function TextBlock({ text }) {
  if (!text.trim()) return null;

  const lines = text.split("\n");

  return (
    <div className="text-block">
      {lines.map((line, index) => {
        const trimmed = line.trim();

        if (trimmed.startsWith("### "))
          return <h4 key={index}>{trimmed.slice(4)}</h4>;

        if (trimmed.startsWith("## "))
          return <h3 key={index}>{trimmed.slice(3)}</h3>;

        if (trimmed.startsWith("# "))
          return <h2 key={index}>{trimmed.slice(2)}</h2>;

        if (/^[-\\\*]\s+/.test(trimmed))
          return (
            <div className="answer-list" key={index}>
              <span>•</span>

              {trimmed.replace(/^[-\\\*]\s+/, "")}
            </div>
          );

        if (/^\d+\.\s+/.test(trimmed))
          return (
            <div className="answer-list" key={index}>
              <span>{trimmed.match(/^\d+/)[0]}.</span>

              {trimmed.replace(/^\d+\.\s+/, "")}
            </div>
          );

        return <p key={index}>{formatInline(line)}</p>;
      })}
    </div>
  );
}

function formatInline(text) {
  const pieces = text.split(
    /(`[^`]+`|\\\\\\\*\\\\\\\*[^\\\*]+\\\\\\\*\\\\\\\*)/g,
  );

  return pieces.map((piece, index) => {
    if (piece.startsWith("`") && piece.endsWith("`"))
      return (
        <code className="inline-code" key={index}>
          {piece.slice(1, -1)}
        </code>
      );

    if (piece.startsWith("\\\*\\\*") && piece.endsWith("\\\*\\\*"))
      return <strong key={index}>{piece.slice(2, -2)}</strong>;

    return <React.Fragment key={index}>{piece}</React.Fragment>;
  });
}

function CodeBlock({ language, code }) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(code);

      setCopied(true);

      setTimeout(() => setCopied(false), 1600);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="code-block">
      <div className="code-header">
        <span>{language || "code"}</span>

        <button onClick={copy}>
          {copied ? <Check size={13} /> : <Copy size={13} />}{" "}
          {copied ? "Copied" : "Copy code"}
        </button>
      </div>

      <pre>
        <code>{code}</code>
      </pre>
    </div>
  );
}


export { Message, CopyButton, RichAnswer, TextBlock, CodeBlock };
