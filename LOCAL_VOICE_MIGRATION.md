# Local Voice Migration Guide

## 1. Purpose

This migration replaces paid cloud audio API calls with local speech models.

### Previous configuration

- OpenRouter/OpenAI audio APIs
- Cloud-based STT
- Cloud-based TTS

### New configuration

- faster-whisper for STT
- Piper for TTS
- Local CPU-based speech processing

## 2. Model configuration

### Speech-to-Text

Library: faster-whisper

Model: small

Device: CPU

Compute type: INT8

Features:

- Multilingual speech recognition
- Automatic language detection
- Local inference
- No per-request API charges

### Text-to-Speech

Engine: Piper

Configured voices:

- English: en_US-lessac-medium
- Hindi: hi_IN-pratham-medium
- Telugu: te_IN-maya-medium

## 3. Files modified

| File                            | Change                              |
| ------------------------------- | ----------------------------------- |
| backend/app/voice/stt.py        | Local faster-whisper implementation |
| backend/app/voice/tts.py        | Local Piper implementation          |
| backend/app/core/config.py      | Local voice settings                |
| backend/app/api/routes/voice.py | Local STT/TTS endpoints             |
| backend/requirements.txt        | Local voice dependencies            |
| backend/.env                    | Local voice configuration           |

## 4. New files

- backend/download_piper_voices.ps1
- backend/VOICE_GUIDE.md
- backend/.env.example
- backend/.gitignore

## 5. Installation

Open PowerShell in the backend directory.

Activate the virtual environment:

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

## 6. Environment configuration

Add the following to backend/.env:

```ini
VOICE_INPUT_ENABLED=true
STT_MODEL=small
STT_DEVICE=cpu
STT_COMPUTE_TYPE=int8
STT_BEAM_SIZE=5
STT_CPU_THREADS=4

VOICE_OUTPUT_ENABLED=true
PIPER_MODEL_DIR=models/piper

PIPER_VOICE_EN=models/piper/en_US-lessac-medium.onnx
PIPER_VOICE_HI=models/piper/hi_IN-pratham-medium.onnx
PIPER_VOICE_TE=models/piper/te_IN-maya-medium.onnx

VOICE_MAX_UPLOAD_BYTES=20971520
TTS_MAX_CHARS=900
TTS_MAX_SENTENCES=7
```

Keep existing MongoDB Atlas and authentication settings.

## 7. Run the application

Backend:

```powershell
python run.py
```

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

## 8. Validation

Test the following:

1. English speech recognition.
2. Telugu speech recognition.
3. Hindi speech recognition.
4. English audio response.
5. Telugu audio response.
6. Hindi audio response.
7. Empty audio handling.
8. Background noise handling.
9. Long response speech filtering.
10. Authentication session remains active.

## 9. Existing components preserved

The following components should remain unchanged:

- MongoDB Atlas connection
- Atlas Vector Search
- Document ingestion
- RAG retrieval
- MCP servers
- Agent routing
- Ollama LLM
- Authentication and RBAC
- Audit logging
- Error logging
- React chat interface

## 10. Important

Do not delete the old project backup until all voice tests pass.

The Piper model files and Whisper model are downloaded separately.

The local voice pipeline removes per-request cloud audio API charges, but initial downloads require internet access.

Review the individual voice-model licenses before commercial distribution.
