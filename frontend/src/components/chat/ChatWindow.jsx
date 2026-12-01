import React from "react";
import { LandingPage, WorkingIndicator } from "./ChatEmptyState.jsx";
import { Message } from "./ChatMessage.jsx";

export default function ChatWindow({
  chatRef,
  messages,
  busy,
  workingLabel,
  send,
}) {
  const showWorkingIndicator = Boolean(busy && workingLabel);

  return (
    <section className="chat-scroll" ref={chatRef}>
      {messages.length === 0 ? (
        <>
          <LandingPage onExample={send} />

          {showWorkingIndicator && <WorkingIndicator label={workingLabel} />}
        </>
      ) : (
        <div className="conversation">
          {messages.map((message, index) => (
            <Message
              key={message.id || message._id || `${message.role}-${index}`}
              message={message}
            />
          ))}

          {showWorkingIndicator && <WorkingIndicator label={workingLabel} />}
        </div>
      )}
    </section>
  );
}
