import React, { useState } from "react";
import { Mic, MicOff, FileText, Volume2, Send } from "lucide-react";

export default function ChatInput({
  input,
  setInput,
  busy,
  send,
  recording,
  toggleRecording,
  audioFileRef,
  transcribeBlob,
  replayLatestAnswer,
  hasLatestAnswer,
  voiceError,
}) {
  const handleRecording = () => toggleRecording();
  const handleAudioFile = (event) => {
    const file = event.target.files?.[0];
    if (file) transcribeBlob(file, file.name, "auto");
    // Allows selecting the same file again after a failed attempt.
    event.target.value = "";
  };

  return (
    <div className="composer-area">
      <div className="composer">
        <textarea
          value={input}
          onChange={(event) => setInput(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              send();
            }
          }}
          placeholder="Ask about Python, AWS, NIST, or calculate something..."
          rows={1}
          disabled={busy}
        />

        <button
          type="button"
          className="icon-button"
          onClick={handleRecording}
          disabled={busy}
          title={recording ? "Stop recording" : "Start voice input"}
          aria-label={recording ? "Stop recording" : "Start voice input"}
        >
          {recording ? <MicOff size={18} /> : <Mic size={18} />}
        </button>

        <button
          type="button"
          className="icon-button"
          onClick={() => audioFileRef.current?.click()}
          disabled={busy || recording}
          title="Upload audio"
          aria-label="Upload audio"
        >
          <FileText size={18} />
        </button>
        <input
          ref={audioFileRef}
          type="file"
          accept="audio/*,.wav,.mp3,.m4a,.webm,.ogg,.flac"
          hidden
          onChange={handleAudioFile}
        />

        <button
          type="button"
          className="icon-button"
          onClick={replayLatestAnswer}
          disabled={!hasLatestAnswer}
          title="Read the latest agent answer aloud"
          aria-label="Read the latest agent answer aloud"
        >
          <Volume2 size={18} />
        </button>

        <button
          type="button"
          className="send-button"
          disabled={busy || !input.trim()}
          onClick={() => send()}
          aria-label="Send message"
        >
          <Send size={17} />
        </button>
      </div>

      {voiceError && (
        <div
          className="composer-hint"
          role="alert"
          style={{ color: "#b42318" }}
        >
          {voiceError}
        </div>
      )}
      <div className="composer-hint">
        Enter to send · Shift + Enter for a new line ·{" "}
        {recording
          ? "Listening live… click microphone to finish"
          : "Live microphone transcription supported"}{" "}
        · Voice questions may receive spoken answers · Text questions stay
        text-only · Speaker button reads the latest answer aloud
      </div>
    </div>
  );
}
