"""FastAPI app: upload a meeting recording, get back structured notes."""
import os
import shutil
import uuid

from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app import models, schemas
from app.transcription import transcribe_audio
from app.summarizer import summarize_transcript

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

# Create tables on startup (fine for a small SQLite demo project).
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Meeting Notes & Action Item Generator",
    description="Upload a meeting recording and get back a transcript, summary, and action items.",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def serve_frontend():
    """Serve the dashboard UI at the root URL."""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.post("/meetings/upload", response_model=schemas.MeetingOut)
async def upload_meeting(
    file: UploadFile = File(...), db: Session = Depends(get_db)
):
    """Accepts an audio file, transcribes it, summarizes it, and stores everything."""
    allowed_ext = (".mp3", ".wav", ".m4a", ".mp4", ".webm")
    if not file.filename.lower().endswith(allowed_ext):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {allowed_ext}",
        )

    # Save the upload to disk with a unique name.
    temp_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4().hex}_{file.filename}")
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        transcript = transcribe_audio(temp_path)
        if not transcript.strip():
            raise HTTPException(
                status_code=422, detail="Could not transcribe any speech from the file."
            )

        result = summarize_transcript(transcript)

        meeting = models.Meeting(
            filename=file.filename,
            transcript=transcript,
            summary=result["summary"],
        )
        db.add(meeting)
        db.flush()  # get meeting.id before adding action items

        for item in result.get("action_items", []):
            db.add(
                models.ActionItem(
                    meeting_id=meeting.id,
                    task=item.get("task", ""),
                    owner=item.get("owner"),
                    deadline=item.get("deadline"),
                )
            )

        db.commit()
        db.refresh(meeting)
        return meeting

    finally:
        # Clean up the temp audio file whether we succeeded or not.
        if os.path.exists(temp_path):
            os.remove(temp_path)


@app.get("/meetings", response_model=list[schemas.MeetingListItem])
def list_meetings(db: Session = Depends(get_db)):
    return db.query(models.Meeting).order_by(models.Meeting.created_at.desc()).all()


@app.get("/meetings/{meeting_id}", response_model=schemas.MeetingOut)
def get_meeting(meeting_id: int, db: Session = Depends(get_db)):
    meeting = db.query(models.Meeting).filter(models.Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return meeting


@app.delete("/meetings/{meeting_id}")
def delete_meeting(meeting_id: int, db: Session = Depends(get_db)):
    meeting = db.query(models.Meeting).filter(models.Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    db.delete(meeting)
    db.commit()
    return {"detail": "Meeting deleted"}
