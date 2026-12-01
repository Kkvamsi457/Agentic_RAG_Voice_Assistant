# Voice frontend fixes

This package is based on the OLD frontend ZIP so the existing browser live speech recognition flow is preserved.

Changes:
1. Restored/retained Web Speech API live recognition as the first microphone path. Interim and final transcript text appears in the chat input while speaking. The existing MediaRecorder + backend transcription path remains as a fallback for browsers without Web Speech API.
2. Voice-originated questions request forced TTS playback; typed messages use the existing spoken-replies toggle.
3. TTS now accepts a valid audio response when the backend omits the optional `X-TTS-Status` header. An explicit non-spoken status is still respected.
4. TTS validates that a non-empty audio file was returned and reports errors.

No backend files were changed. Browser live transcription depends on browser support for SpeechRecognition (Chrome/Edge generally support it). If the browser does not support it, the fallback transcribes after recording stops; it cannot show interim words live.
