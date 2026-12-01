# Local Multilingual Voice Agent Guide

## 1. Overview

The Atlas Agentic RAG application uses local speech models for voice input and output.

The voice system consists of:

- Speech-to-Text: faster-whisper
- STT Model: small
- Text-to-Speech: Piper
- English Voice: en_US-lessac-medium
- Hindi Voice: hi_IN-pratham-medium
- Telugu Voice: te_IN-maya-medium

No OpenAI or OpenRouter audio API key is required.

The existing Ollama, MongoDB Atlas, RAG, MCP, authentication and frontend components remain unchanged.

## 2. Speech-to-Text

The faster-whisper library converts recorded audio into text.

Configuration:

```ini
STT_MODEL=small
STT_DEVICE=cpu
STT_COMPUTE_TYPE=int8
STT_BEAM_SIZE=5
STT_CPU_THREADS=4
```

The model supports multilingual speech recognition and automatic language detection.

The first execution downloads the model automatically.

## 3. Text-to-Speech

Piper generates speech locally.

Supported configured voices:

| Language | Voice                |
| -------- | -------------------- |
| English  | en_US-lessac-medium  |
| Hindi    | hi_IN-pratham-medium |
| Telugu   | te_IN-maya-medium    |

Piper voice models must be downloaded before using TTS.

## 4. Installation

Activate the backend environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Download Piper voices:

```powershell
powershell -ExecutionPolicy Bypass -File .\download_piper_voices.ps1
```

## 5. Start the backend

```powershell
python run.py
```

Swagger documentation:

http://127.0.0.1:8000/docs

## 6. Voice API endpoints

### Speech-to-Text

POST:

```text
/api/voice/transcribe
```

Authentication:

Bearer token required.

Input:

Multipart audio file.

Output:

- Transcript
- Detected language
- Transcription duration
- STT provider and model

### Text-to-Speech

POST:

```text
/api/voice/speak
```

Authentication:

Bearer token required.

Example request:

```json
{
  "text": "Hello! How can I help you today?",
  "force": false
}
```

Output:

WAV audio response when speech generation succeeds.

## 7. Voice processing flow

1. User records audio.
2. Frontend uploads the audio to the backend.
3. faster-whisper transcribes the audio.
4. Transcript is submitted to the existing agent.
5. Agent selects the appropriate tools.
6. RAG retrieves relevant information from MongoDB Atlas.
7. Ollama generates the response.
8. TTS checks whether the response is suitable for speech.
9. Piper generates audio.
10. Frontend plays the response.

## 8. Troubleshooting

### Whisper model download fails

Check internet connectivity and retry the transcription request.

### Piper model not found

Run:

```powershell
powershell -ExecutionPolicy Bypass -File .\download_piper_voices.ps1
```

Check that the ONNX and matching JSON files exist.

### No speech detected

Speak clearly, reduce background noise and record again.

### Audio playback fails

Check that the API returns audio/wav and that the browser can play WAV audio.

### Backend dependency errors

Run:

```powershell
pip install -r requirements.txt
```

## 9. Resource considerations

The small Whisper model is a practical starting point for a 16 GB RAM computer.

CPU INT8 is configured to reduce memory usage.

Only one Whisper model instance is loaded and reused.

Piper voices are loaded when needed and cached.

## 10. Important notes

- Whisper model files download on first use.
- Piper voice files are downloaded separately.
- Voice processing runs locally.
- Internet is needed for initial model downloads.
- Other application components may still use network services.
- Review individual model licenses before commercial distribution.
