# AI Meeting Notes & Action Item Generator — Full Documentation

A complete, step-by-step guide to what this project is, how it was built, every
tool/download required, and how to run and extend it. Built entirely with
**free, local tools** — no API keys, no billing.

---

## 1. What this project does

Upload a meeting recording (audio file) and get back, automatically:

1. A full **transcript** of what was said (speech-to-text)
2. A short **AI-generated summary** of the meeting
3. A structured list of **action items** — each with a task, an owner, and a deadline (if mentioned)

Everything is saved to a database so you can browse past meetings later.

```
Audio file  →  Whisper (speech-to-text)  →  Local LLM (summarize + extract)  →  SQLite (save)
```

---

## 2. Tech stack & why each piece was chosen

| Layer | Tool | Why | Cost |
|---|---|---|---|
| Backend API | **FastAPI** | Modern, fast, auto-generates interactive API docs (`/docs`) for free | Free |
| Speech-to-text | **faster-whisper** | Runs OpenAI's real Whisper model, but 100% locally via CTranslate2 — no API key, no per-minute billing | Free |
| Summarization / action items | **Ollama + Llama 3.1** | Runs a real large language model on your own machine — no OpenAI API key, no per-token billing | Free |
| Database | **SQLite** (via SQLAlchemy) | Zero-config, file-based database — perfect for a portfolio project, no server to install | Free |
| Frontend | **Plain HTML/CSS/JS** served by FastAPI | No build tooling needed (no React/Node required), fast to build, looks professional | Free |

**The key idea:** OpenAI's hosted Whisper API and GPT API both cost money per use.
This project uses the *same underlying technology* (Whisper model, and an LLM
comparable to GPT) but runs both **locally on your computer** instead of
calling a paid cloud API. You get the same skills on your resume — API
design, AI integration, prompt engineering, structured data extraction —
without spending anything.

---

## 3. Downloads / installs required

You need three things installed on your machine before running the project.

### 3.1 Python 3.10+
Check if you already have it:
```bash
python3 --version
```
If not installed, download from [python.org](https://www.python.org/downloads/) (free).

### 3.2 Ollama (runs the local LLM)
Download the free desktop app from **[https://ollama.com](https://ollama.com)** and install it like any Mac/Windows app.

Once installed, open a terminal and pull the model (this downloads ~4.9 GB, one-time only):
```bash
ollama pull llama3.1
```
Ollama runs a small background server automatically after install (and usually
auto-starts on login). You can check it's running with:
```bash
ollama list
```

### 3.3 Python packages (installed into a virtual environment)
Everything else — FastAPI, faster-whisper, SQLAlchemy, etc. — is installed via
`pip` from `requirements.txt` (see Section 5). No manual downloads needed;
`faster-whisper` downloads its speech model (~150 MB for the `base` size)
automatically the first time you transcribe something.

**Nothing else needs to be downloaded manually.** No OpenAI account, no API
key, no credit card.

---

## 4. Project structure

```
AIMeetingAssistant/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app — defines all API routes, serves the frontend
│   ├── database.py          # SQLite connection/session setup (SQLAlchemy)
│   ├── models.py            # Database tables: Meeting, ActionItem
│   ├── schemas.py           # Pydantic models — shape of API request/response JSON
│   ├── transcription.py     # Wraps faster-whisper — turns audio into text
│   ├── summarizer.py        # Wraps Ollama — turns text into summary + action items
│   └── static/               # The web UI
│       ├── index.html
│       ├── styles.css
│       └── app.js
├── uploads/                  # Temp storage for uploaded audio (auto-cleaned per request)
├── venv/                     # Python virtual environment (created locally, not shared)
├── meeting_notes.db          # SQLite database file (auto-created on first run)
├── requirements.txt          # List of Python packages needed
├── README.md                 # Quick-start instructions
└── DOCUMENTATION.md          # This file
```

---

## 5. Step-by-step: how it was built (and how to rebuild/run it)

### Step 1 — Set up the environment
```bash
cd AIMeetingAssistant
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```
`requirements.txt` contains:
```
fastapi              # web framework for the API
uvicorn[standard]    # the server that runs FastAPI
sqlalchemy           # talks to the SQLite database using Python objects
faster-whisper       # local speech-to-text engine
requests             # HTTP library (dependency of faster-whisper)
python-multipart     # lets FastAPI accept file uploads
ollama               # Python client that talks to the local Ollama server
pydantic             # validates/shapes API request & response data
```

### Step 2 — Database layer (`database.py`, `models.py`)
- `database.py` opens a connection to a local file, `meeting_notes.db`, using
  SQLAlchemy, and provides a reusable session for each request.
- `models.py` defines two tables:
  - **Meeting**: `id`, `filename`, `transcript`, `summary`, `created_at`
  - **ActionItem**: `id`, `meeting_id` (linked to a Meeting), `task`, `owner`, `deadline`

Tables are auto-created the first time the app starts (`Base.metadata.create_all`) — no manual database setup needed.

### Step 3 — Transcription module (`transcription.py`)
Loads a `faster-whisper` model (the `base` size — a good speed/accuracy
balance for a laptop) once, and reuses it for every request:
```python
model = WhisperModel("base", device="cpu", compute_type="int8")
segments, _ = model.transcribe(audio_path)
```
This is the local, free stand-in for OpenAI's Whisper API.

### Step 4 — Summarization module (`summarizer.py`)
Sends the transcript to the local LLM (Llama 3.1, running inside Ollama) with
a carefully written prompt asking for **strict JSON output**:
```json
{
  "summary": "...",
  "action_items": [
    {"task": "...", "owner": "...", "deadline": "..."}
  ]
}
```
The response is parsed as JSON. If the model ever returns something slightly
malformed, there's a fallback that still saves the raw summary text instead
of crashing — this defensive parsing is a realistic engineering detail worth
mentioning in an interview.

### Step 5 — API routes (`main.py`)
| Method | Path | What it does |
|---|---|---|
| `POST` | `/meetings/upload` | Accepts an audio file → transcribes → summarizes → saves to DB → returns the full structured result |
| `GET` | `/meetings` | Lists all past meetings (id, filename, summary, date) |
| `GET` | `/meetings/{id}` | Returns full detail for one meeting, including its action items |
| `DELETE` | `/meetings/{id}` | Deletes a meeting and its action items |
| `GET` | `/` | Serves the web dashboard (`static/index.html`) |
| `GET` | `/docs` | Auto-generated interactive API documentation (built into FastAPI, free) |

The upload flow, step by step, inside `upload_meeting()`:
1. Validate the file extension (`.mp3`, `.wav`, `.m4a`, `.mp4`, `.webm`)
2. Save the uploaded file to a temp path in `uploads/`
3. Call `transcribe_audio()` → get transcript text
4. Call `summarize_transcript()` → get `{summary, action_items}`
5. Save a new `Meeting` row + one `ActionItem` row per extracted item
6. Delete the temp audio file (cleanup)
7. Return the saved meeting as JSON

### Step 6 — Frontend (`static/`)
A plain HTML/CSS/JS dashboard (no React/build step required) that calls the
API directly from the browser using `fetch()`:
- **Dashboard** — stat tiles (total meetings, action items, words transcribed, latest meeting)
- **Upload panel** — drag-and-drop or click-to-browse audio upload, with a loading state while Whisper/Ollama process it
- **Recent meetings grid** — cards you can click to open a detail modal (summary, action items, full transcript)

The frontend is served directly by FastAPI (`app.mount("/static", ...)` +
a root `/` route returning `index.html`), so there's no separate frontend
server needed.

### Step 7 — Run it
```bash
cd AIMeetingAssistant
source venv/bin/activate
uvicorn app.main:app --reload
```
Then open **http://127.0.0.1:8000** in a browser for the dashboard, or
**http://127.0.0.1:8000/docs** for the raw interactive API.

> Make sure Ollama is running in the background (it usually auto-starts; if
> not, run `ollama serve` in a separate terminal).

### Step 8 — Test it
1. Go to http://127.0.0.1:8000
2. Drag in a short `.mp3`/`.wav`/`.m4a` recording (or record a quick voice memo on your phone and AirDrop/transfer it over)
3. Wait ~10-40 seconds (first request is slower while Ollama loads the model into memory; later ones are faster)
4. See the transcript, summary, and action items appear — click the meeting card to see full detail

---

## 6. How data flows through the system (full picture)

```
┌─────────────┐     1. Upload audio      ┌──────────────────┐
│   Browser   │ ────────────────────────▶│  FastAPI          │
│  (index.html)│                          │  POST /meetings/  │
└─────────────┘                          │       upload      │
      ▲                                  └─────────┬──────────┘
      │                                             │ 2. save temp file
      │                                             ▼
      │                                  ┌──────────────────┐
      │                                  │ faster-whisper    │
      │                                  │ (local Whisper)   │
      │                                  └─────────┬──────────┘
      │                                             │ 3. transcript text
      │                                             ▼
      │                                  ┌──────────────────┐
      │                                  │ Ollama (Llama 3.1)│
      │                                  │ (local LLM)       │
      │                                  └─────────┬──────────┘
      │                                             │ 4. {summary, action_items}
      │                                             ▼
      │                                  ┌──────────────────┐
      │                                  │ SQLite            │
      │                                  │ meeting_notes.db  │
      │                                  └─────────┬──────────┘
      │                                             │ 5. saved row(s)
      │        6. JSON response (transcript,        │
      └──────  summary, action items)  ◀────────────┘
```

---

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| `ERROR: [Errno 48] Address already in use` | Something is already running on port 8000. Run `pkill -f "uvicorn app.main:app"` then try again. |
| Upload takes ~30-40s the first time | Normal — Ollama is loading the 4.9GB model into memory. Later requests are faster since the model stays warm. |
| `ModuleNotFoundError: No module named 'requests'` | Run `pip install requests` (already included in `requirements.txt` now, but if you set the venv up before that fix, install manually). |
| Ollama connection errors | Make sure Ollama is running: `ollama list` (or `ollama serve` in a separate terminal), and that you've run `ollama pull llama3.1` at least once. |
| No action items detected | Expected for short/casual clips — the LLM only extracts items that sound like real assigned tasks with an owner/deadline. |

---

## 8. How this maps to the resume bullet points

| Resume line | Where it lives in the code |
|---|---|
| "Developed an AI-powered meeting assistant that converts meeting recordings into structured meeting notes" | Whole project — `app/main.py` orchestrates the pipeline |
| "Integrated OpenAI Whisper for speech-to-text transcription" | `app/transcription.py` — real Whisper model, run locally via faster-whisper |
| "Generated AI-powered meeting summaries and extracted action items, owners, and deadlines using GPT" | `app/summarizer.py` — local LLM (Llama 3.1) with a structured-output prompt |
| "Developed FastAPI endpoints to process meeting recordings and return structured meeting outputs" | `app/main.py` — `/meetings/upload`, `/meetings`, `/meetings/{id}` |
| "Stored meeting transcripts, summaries, and action items using SQLite" | `app/models.py`, `app/database.py` |

---

## 9. Optional next steps

- **Swap in real OpenAI APIs later** — replace the internals of `transcription.py` and `summarizer.py` with calls to `client.audio.transcriptions.create()` and `client.chat.completions.create()`. Nothing else in the app needs to change.
- **Deploy it** — host on Render/Railway (free tiers exist) so it's a live demo link, not just local.
- **Add authentication** — if you want multiple users, each with their own meetings.
- **Export to PDF/Markdown** — a "download notes" button for each meeting.
