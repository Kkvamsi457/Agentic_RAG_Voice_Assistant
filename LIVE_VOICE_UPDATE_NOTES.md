# Atlas live voice update

## Changes

- Replaces the language selector with browser-locale selection internally.
- Uses the browser Web Speech API with interim results so recognized words appear while speaking.
- Automatically submits the final recognized utterance when the microphone is stopped.
- Falls back to the existing recorded-audio + faster-whisper upload flow when Web Speech API is unavailable.
- Voice-originated questions automatically request spoken answers; typed questions still follow the spoken-replies toggle.
- Handles JSON responses from the TTS endpoint and reports disabled TTS clearly.

## Install backend dependencies

From the backend folder, activate the virtual environment and run:

```powershell
pip install -r requirements.txt
```

## Important voice configuration

Ensure backend `.env` contains:

```env
VOICE_INPUT_ENABLED=true
VOICE_OUTPUT_ENABLED=true
```

The configured Piper `.onnx` voice models and their matching `.onnx.json` files must exist at the paths configured by `PIPER_VOICE_EN`, `PIPER_VOICE_HI`, and `PIPER_VOICE_TE`.

## Live recognition note

Live interim transcription uses the browser's Web Speech API and the browser/OS speech locale (`navigator.language`). Browser support and language availability vary. Browsers without Web Speech API use the slower upload-based faster-whisper fallback. The browser API does not expose universal language auto-detection; for reliable multilingual live recognition across arbitrary English/Hindi/Telugu switching, a backend WebSocket streaming ASR service is a separate next step.
