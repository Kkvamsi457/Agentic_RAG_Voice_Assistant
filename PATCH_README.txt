
ATLAS AGENTIC RAG - LOCAL MULTILINGUAL VOICE PATCH
==================================================

PURPOSE
-------
This patch changes the voice processing implementation from
cloud audio APIs to local speech models.

STT:
    faster-whisper
    Model: small
    Device: CPU
    Compute: INT8

TTS:
    Piper
    English: en_US-lessac-medium
    Hindi: hi_IN-pratham-medium
    Telugu: te_IN-maya-medium


FILES TO REPLACE
----------------
1. backend/app/voice/stt.py
2. backend/app/voice/tts.py
3. backend/app/core/config.py
4. backend/app/api/routes/voice.py
5. backend/requirements.txt
6. backend/VOICE_GUIDE.md
7. backend/.env.example
8. backend/.gitignore


FILES TO ADD
------------
1. backend/download_piper_voices.ps1
2. LOCAL_VOICE_MIGRATION.md
3. PATCH_README.txt


INSTALLATION
------------

1. Take a backup of your existing project.

2. Apply the modified Python files.

3. Update backend/.env with the local voice settings.

4. Activate the backend virtual environment:

   .venv\Scripts\Activate.ps1

5. Install dependencies:

   pip install -r requirements.txt

6. Download Piper voices:

   powershell -ExecutionPolicy Bypass -File .\download_piper_voices.ps1

7. Start backend:

   python run.py

8. Start frontend:

   cd frontend
   npm run dev


IMPORTANT
---------
Do not replace your existing .env with .env.example.

Keep your existing:
- MongoDB Atlas credentials
- AUTH_SECRET_KEY
- ADMIN_PASSWORD
- Ollama settings

Do not remove your existing frontend files.

Do not delete your old project backup until testing is complete.


EXPECTED RESULT
---------------
The application should use:

- Local faster-whisper for speech recognition.
- Local Piper for speech generation.
- Existing MongoDB Atlas for vector retrieval.
- Existing Ollama model for reasoning.
- Existing MCP tools and agent workflow.

No OpenAI or OpenRouter audio API key is required
for the new local voice pipeline.
