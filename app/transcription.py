"""Speech-to-text transcription using faster-whisper (local, free, no API key).

faster-whisper runs the same Whisper models OpenAI uses, but entirely on your
own machine via CTranslate2 — no network calls, no per-minute billing.
"""
from faster_whisper import WhisperModel

# "base" is a good speed/accuracy tradeoff on CPU for a demo project.
# Options: tiny, base, small, medium, large-v3 (bigger = slower + more accurate).
_MODEL_SIZE = "base"
_model: WhisperModel | None = None


def _get_model() -> WhisperModel:
    """Lazily load the model once and reuse it across requests."""
    global _model
    if _model is None:
        # compute_type="int8" keeps CPU memory/time low; switch to "float16" if you have a GPU.
        _model = WhisperModel(_MODEL_SIZE, device="cpu", compute_type="int8")
    return _model


def transcribe_audio(audio_path: str) -> str:
    """Transcribe an audio file to plain text."""
    model = _get_model()
    segments, _info = model.transcribe(audio_path, beam_size=5)
    return " ".join(segment.text.strip() for segment in segments)
