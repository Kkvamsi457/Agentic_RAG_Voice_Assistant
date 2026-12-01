const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

/** Upload an audio Blob/File and return normalized STT metadata. */
export async function transcribeAudio(
  blob,
  filename = "recording.webm",
  authenticatedFetch,
  language = "en",
) {
  if (!(blob instanceof Blob) || blob.size === 0) {
    throw new Error(
      "The selected audio file is empty. Please record or choose another file.",
    );
  }

  if (typeof authenticatedFetch !== "function") {
    throw new Error("Authentication is unavailable. Please sign in again.");
  }

  const form = new FormData();
  form.append("audio", blob, filename || "recording.webm");
  form.append("language", language || "en");

  let response;

  try {
    response = await authenticatedFetch(`${API}/api/voice/transcribe`, {
      method: "POST",
      // Do not set Content-Type manually.
      // The browser adds the multipart boundary automatically.
      body: form,
    });
  } catch (error) {
    throw new Error(
      error?.message || "Unable to reach the voice transcription service.",
    );
  }

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail =
      typeof data.detail === "string"
        ? data.detail
        : "Unable to transcribe audio.";

    throw new Error(detail);
  }

  const transcript = String(data.transcript || "").trim();

  if (!transcript) {
    throw new Error("No speech was recognized. Please try again.");
  }

  return {
    ...data,
    transcript,
    input_mode: "voice",
    requested_language: data.requested_language || language || "en",
  };
}

/** Request text-to-speech audio from the backend. */
export async function requestSpeech(text, authenticatedFetch, force = false) {
  const response = await authenticatedFetch(`${API}/api/voice/speak`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      text,
      force,
    }),
  });

  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(data.detail || "Speech synthesis failed.");
  }

  // Some backend builds return a WAV response without the optional
  // X-TTS-Status header. Only treat an explicit non-spoken status as skipped.
  const ttsStatus = response.headers.get("X-TTS-Status");
  if (ttsStatus && ttsStatus.toLowerCase() !== "spoken") {
    return false;
  }

  const audioBlob = await response.blob();
  if (!audioBlob.size) {
    throw new Error("The speech service returned an empty audio file.");
  }

  const contentType = (response.headers.get("content-type") || "").toLowerCase();
  if (!contentType.startsWith("audio/") && ttsStatus?.toLowerCase() !== "spoken") {
    throw new Error("The speech service did not return an audio file.");
  }

  const objectUrl = URL.createObjectURL(audioBlob);
  const player = new Audio(objectUrl);

  player.onended = () => URL.revokeObjectURL(objectUrl);
  player.onerror = () => URL.revokeObjectURL(objectUrl);

  try {
    await player.play();
    return true;
  } catch (error) {
    URL.revokeObjectURL(objectUrl);
    throw error;
  }
}
