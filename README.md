# ANVAYA — Voice-First Assistant for ASHA Workers

**Less time on paperwork. More time for people.**

ANVAYA is a functional voice-first healthcare assistant prototype built for ASHA (Accredited Social Health Activist) workers in India. Instead of filling out repetitive paper forms, an ASHA worker can speak naturally about a household visit in **English (`en-IN`)**, **Kannada (`kn-IN`)**, or **Hindi (`hi-IN`)**. ANVAYA transcribes her speech, extracts structured visit details, speaks back a confirmation summary, and saves the visit and follow-up reminder to SQLite only after explicit confirmation.

## Key Features

- **ANVAYA Daily Companion (`Home`)**: Opens with a database-driven daily briefing (*"Good morning! You have X planned visits today, Y pending follow-ups, and Z overdue reminders."*), a **Play Briefing** button, priority follow-up tasks, and quick voice launch without exposing sensitive clinical details on the Home dashboard.
- **Voice-First Household Visit Logging**: Real microphone input via Browser Web Speech API (`SpeechRecognition`) with automatic local `faster-whisper` audio fallback (`POST /api/voice/transcribe`), audio-reactive waveform, confidence checking, editable transcript fallback, and spoken confirmation via `SpeechSynthesis`.
- **Smart Visit Checklist**: Select a visit category (`Maternal Health`, `Child Health`, `Immunisation`, `General Follow-up`) and watch fields populate live from speech while missing details are highlighted—without diagnosing conditions or prescribing medicines.
- **Duplicate Record Detection**: Checks SQLite before saving (`POST /api/visits/check-duplicate` + HTTP 409 safety guard) and prompts *"A similar visit record already exists. Would you like to review it?"* so workers can review both records instead of overwriting existing data.
- **Voice Follow-ups, Corrections & Queries**:
  - Ask *"Who needs a follow-up tomorrow?"*, *"Who needs a follow-up this week?"*, *"Give me a summary of today's visits."*, *"Show me Lakshmi's details."*, or *"Find beneficiaries in Hebbale."*
  - Mark reminders completed via voice (*"Mark Meena's follow-up as completed."*) or correct a saved visit (*"Correct Lakshmi's last visit: BP is 125 over 80, follow-up on Monday."*) with explicit confirmation before updating SQLite.
- **Kannada, English & Multilingual Support**: Prioritises **Kannada (`kn-IN`)**, **English (`en-IN`)**, and **Hindi (`hi-IN`)** quick pills alongside 10 additional regional languages, plus best-effort mixed Kanglish commands (e.g., *"Lakshmi ge next Friday checkup ide, reminder haaku."*) with editable transcript correction.
- **Voice-to-Report Generator (`Reports`)**: Say *"Generate my weekly report."* / *"Generate my daily report."* or open **Reports** to view daily/weekly summaries, hear them spoken aloud, export `.txt` summaries, export official `.csv` registers, and print formatted sheets.
- **Privacy & Safety**: Never saves without confirmation; never invents missing fields; includes a **Privacy Lock** toggle in the header (**Demo PIN: `1234`**) protecting Beneficiary, Follow-up, and Report tabs; makes no external government database claims.
- **5 Navigation Sections**: **Home**, **Voice Assistant**, **Beneficiaries**, **Follow-ups**, **Reports**.
- **Zero Paid API Keys Required**: Uses a modular deterministic multilingual parser (`DeterministicVoiceParser`) with a clean interface (`BaseVoiceParser`) ready for future LLM integration.

## Tech Stack

- **Frontend**: React, TypeScript, Vite, Responsive CSS, Lucide Icons
- **Backend**: Python, FastAPI, SQLite, Pydantic
- **Voice**: Browser Web Speech API (`SpeechRecognition` / `webkitSpeechRecognition`) + `SpeechSynthesis` + Web Audio API (`AnalyserNode`)
- **Deployment**: Docker & Docker Compose

## Quick Start with Docker Compose

ANVAYA starts with no `.env` file and no external API keys:

```bash
cd anvaya
docker compose up --build
```

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **Health Check**: http://localhost:8000/api/health

SQLite data is persisted in the `anvaya_sqlite_data` Docker volume (`/app/data/anvaya.db`), with idempotent demo seeding on startup (Lakshmi, Meena, Ravi, Asha, Sita).

## Local Development (Without Docker)

### Backend

```bash
cd anvaya/backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Run backend tests:

```bash
cd anvaya/backend
pytest
```

### Frontend

```bash
cd anvaya/frontend
npm install
npm run dev
```

Open http://localhost:5173 in **Google Chrome** or **Microsoft Edge**.

## Browser, Microphone & Network Requirements

- **Live Voice Input (Dual Mode)**:
  - **Browser Web Speech API**: In official Google Chrome or Microsoft Edge with internet access, `SpeechRecognition` streams live words while you speak.
  - **Automatic Local Whisper Fallback**: In embedded/Chromium browsers, Firefox, or when the browser cloud speech service returns a `network` error, ANVAYA seamlessly records real microphone audio via `MediaRecorder` and transcribes it locally on the FastAPI backend using `faster-whisper` (`POST /api/voice/transcribe`, no paid API keys required).
- **Microphone Permission**: Allow microphone access when prompted by the browser. Live microphone capture requires `localhost` or `HTTPS`.
- **Spoken Responses (`SpeechSynthesis`)**: Voice playback quality and regional voice availability depend on the voices installed on your operating system/browser.
- **Manual Transcript Fallback**: If microphone hardware is unavailable or permission is denied, you can still use **Edit Transcript** to test parsing, confirmation, and SQLite persistence.
