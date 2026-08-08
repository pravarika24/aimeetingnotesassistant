# AI Meeting Notes & Action Item Generator

Converts meeting recordings into structured meeting notes: a transcript, an
AI-generated summary, and extracted action items (task, owner, deadline).

**100% free / local stack:**
- **Transcription:** [faster-whisper](https://github.com/SYSTRAN/faster-whisper) — runs OpenAI's Whisper model locally, no API key, no per-minute cost.
- **Summarization / action items:** [Ollama](https://ollama.com) running Llama 3.1 locally — no OpenAI API key, no per-token cost.
- **API:** FastAPI
- **Storage:** SQLite (via SQLAlchemy)

## Setup

### 1. Install Ollama and pull a model
Download Ollama from https://ollama.com, then in a terminal:
```bash
ollama pull llama3.1
```
Leave Ollama running in the background (it starts a local server automatically).

### 2. Set up the Python environment
```bash
cd AIMeetingAssistant
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Run the API
```bash
uvicorn app.main:app --reload
```

### 4. Try it
Open http://127.0.0.1:8000/docs (auto-generated Swagger UI) and use
`POST /meetings/upload` to upload a short `.mp3`/`.wav`/`.m4a` recording.
You'll get back the transcript, summary, and action items as JSON, and it's
saved to `meeting_notes.db`.

## Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/meetings/upload` | Upload an audio file → transcribe, summarize, extract action items, save |
| GET | `/meetings` | List all past meetings (id, filename, summary, date) |
| GET | `/meetings/{id}` | Get full details for one meeting, including action items |
| DELETE | `/meetings/{id}` | Delete a meeting and its action items |

## Notes on scaling to paid APIs later

If you ever want higher accuracy or a hosted version of this project, swap:
- `app/transcription.py` → OpenAI's Whisper API (`client.audio.transcriptions.create`)
- `app/summarizer.py` → OpenAI's Chat Completions API (`gpt-4o-mini`, etc.)

The FastAPI routes and database layer don't need to change at all — this is
one of the benefits of separating transcription/summarization into their own
modules.
