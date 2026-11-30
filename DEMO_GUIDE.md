# ANVAYA — Hackathon Demo Guide

## 1. Starting the Application

### Option A: Docker Compose
```bash
cd anvaya
docker compose up --build
```
Wait until both containers are running, then open **http://localhost:3000**.

### Option B: Local Dev Servers
1. Start the FastAPI backend (`http://127.0.0.1:8000`):
   ```bash
   cd anvaya/backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
2. Start the Vite frontend (`http://localhost:5173`):
   ```bash
   cd anvaya/frontend
   npm.cmd run dev
   ```
3. Open **http://localhost:5173**.

## 2. Browser & Microphone Setup

- **Best Browsers**: Official **Google Chrome** or **Microsoft Edge** support streaming `SpeechRecognition` when online.
- **Automatic Local Whisper Fallback**: In embedded/Chromium browsers, Firefox, or when the browser cloud speech service returns a `network` error, ANVAYA automatically records real microphone audio via `MediaRecorder` and transcribes locally on the FastAPI backend using `faster-whisper` (`POST /api/voice/transcribe`, zero paid API keys).
  - In **Live Speech Mode**, ANVAYA automatically stops when you finish speaking.
  - In **Local Whisper Mic Mode**, tap the microphone button to start, speak your sentence, and **tap the microphone button again** to transcribe.
- Allow **Microphone** permission when prompted and keep **Voice On** active in the header to hear spoken confirmations.

## 3. Core Hackathon Demonstration Flow

### Step 1: ANVAYA Daily Companion (`Home`) & Privacy Lock
- Point out the **anvaya** wordmark, tagline (*"Less time on paperwork. More time for people."*), and the prioritised **ಕನ್ನಡ**, **English**, **हिन्दी** language pills (plus the regional selector dropdown).
- Highlight the **ANVAYA Daily Companion** card displaying real SQLite counts (planned visits today, pending follow-ups, overdue reminders, recent visits), **Play Briefing**, and **Tap to Speak**. Notice no sensitive clinical vitals are exposed on the Home screen.
- Show the **Privacy** button in the header: tapping it locks **Beneficiaries**, **Follow-ups**, and **Reports** behind an ASHA PIN prompt (**Demo PIN: `1234`**).
- Click **Tap to Speak** (or open the **Voice Assistant** tab).

### Step 2: Record a Visit with Smart Visit Checklist & Duplicate Detection
1. In **Voice Assistant**, notice the **Smart Visit Checklist** (`Maternal Health`, `Child Health`, `Immunisation`, `General Follow-up`).
2. Speak clearly:
   > **"I visited Lakshmi today. She is seven months pregnant and needs a check-up on Friday."**
   *(In Local Whisper Mic Mode, tap the mic again when finished speaking.)*
3. **Expected Result**:
   - Live audio waveform reacts while speaking and **Recognised Transcript** appears.
   - **Smart Visit Checklist** highlights recorded items (`Beneficiary Name`, `Visit Date`, `Pregnancy Month`, `Follow-up Reminder Date`) vs missing items without making medical diagnoses.
   - ANVAYA speaks back:
     > *"I understood that you visited Lakshmi today. She is seven months pregnant and needs a follow-up on Friday. Should I save this visit?"*
4. Test **Kanglish (Mixed Kannada + English)** best-effort parsing:
   > **"Lakshmi ge next Friday checkup ide, reminder haaku."**
   - ANVAYA flags mixed-language input so the transcript can be verified/edited, extracts `Lakshmi` and `Friday`, and asks confirmation before saving.
5. Demonstrate **Duplicate Record Detection**:
   - Record or enter **"I visited Sita today for postnatal checkup."** -> ANVAYA detects a similar recent record and asks: *"A similar visit record already exists. Would you like to review it?"* letting you inspect the existing visit before choosing **Save Both Separately** or **Keep Existing (Cancel New)**.
6. Confirm and save a visit via **"Yes, save it."** or **Confirm & Save Visit** and refresh to verify SQLite persistence.

### Step 3: Voice Queries, Reminder Completion & Record Correction
Speak any command (or click the **Quick Database Lookups** buttons):

| Command to Speak | Expected Result |
|---|---|
| **"Who needs a follow-up tomorrow?"** | Queries SQLite `follow_ups` due tomorrow and reads back real results. |
| **"Who needs a follow-up this week?"** | Lists upcoming 7-day follow-ups from SQLite with **Mark Done** actions. |
| **"Show me Lakshmi's details."** | Looks up Lakshmi (`BEN-001`) in SQLite and displays her village, pregnancy duration, notes, and visit history. |
| **"Find beneficiaries in Hebbale."** | Filters saved beneficiaries by village from SQLite. |
| **"Mark Meena's follow-up as completed."** | Opens a confirmation card and updates Meena's reminder in SQLite only after confirmation. |
| **"Correct Lakshmi's last visit: BP is 125 over 80, follow-up on Monday."** | Shows the existing saved visit vs requested correction and updates SQLite only after confirmation. |
| **"Generate my weekly report."** | Compiles confirmed visits and follow-ups from SQLite into a spoken and written summary with a shortcut to **Reports**. |

### Step 4: Beneficiaries, Follow-ups & Voice-to-Report Generator (`Reports`)
- Open **Follow-ups**: View reminders organised by **Due Today**, **Upcoming**, **Overdue**, and **Completed**, **Reschedule**, or **Mark Completed**.
- Open **Beneficiaries**: Filter by category and view full profile history and upcoming immunisations/follow-ups.
- Open **Reports**: Switch between **Daily Report** and **Weekly Report**, click **Read Aloud**, **Export Summary (.txt)**, **Export CSV Register**, or **Print Official Report**, and browse the searchable **Recorded Visit History**.

### Step 5: Safety & Multilingual Handling
- **New Beneficiary Prompt**: Speak *"I visited Kavya today. She is five months pregnant."* -> ANVAYA asks whether to create a new beneficiary profile before saving.
- **Immunisation**: Speak *"Gave Ravi polio drops today, next vaccine in 4 weeks."* -> classified under `Immunisation` with a +28 day follow-up.
- **Unclear / Unrelated Input**: Speak *"I visited someone today."* or *"What is the weather tomorrow?"* -> ANVAYA never guesses or saves; it asks to repeat/clarify or lists supported tasks.
- **Kannada & Regional Languages**: Switch to **ಕನ್ನಡ (kn-IN)** or **हिन्दी (hi-IN)** to switch interface text and receive localised spoken replies where supported by browser TTS.

## 4. Known Limitations

- **Browser TTS Voices**: Spoken playback in regional languages (`kn-IN`, `hi-IN`, `ta-IN`, etc.) depends on the SpeechSynthesis voices installed on the host OS/browser; if a regional TTS voice is missing, the browser falls back to an available voice while still displaying the regional text on screen.
- **Deterministic Parser Scope**: Visit extraction uses a fast, modular rule-based parser (`DeterministicVoiceParser` behind `BaseVoiceParser`) rather than a paid cloud LLM; complex multi-topic paragraphs can be corrected easily using **Edit Transcript** or **Edit Details** before confirmation.
