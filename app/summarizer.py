"""Meeting summarization + action item extraction using a local LLM via Ollama.

Ollama runs open models (Llama 3.1, Mistral, etc.) on your own machine for
free — no OpenAI API key, no per-token cost. Install: https://ollama.com
Then run once in a terminal:  ollama pull llama3.1
"""
import json
import re

import ollama

MODEL_NAME = "llama3.1"

PROMPT_TEMPLATE = """You are an assistant that turns raw meeting transcripts into
structured notes. Read the transcript below and respond with ONLY valid JSON
(no markdown fences, no commentary) in exactly this shape:

{{
  "summary": "2-4 sentence summary of what was discussed and decided",
  "action_items": [
    {{"task": "short description of the task", "owner": "person responsible or null", "deadline": "date/deadline mentioned or null"}}
  ]
}}

If no action items are mentioned, return an empty list for "action_items".

Transcript:
\"\"\"
{transcript}
\"\"\"
"""


def _extract_json(raw_text: str) -> dict:
    """Best-effort extraction of a JSON object from the model's raw response."""
    match = re.search(r"\{.*\}", raw_text, re.DOTALL)
    if not match:
        raise ValueError(f"No JSON object found in model output: {raw_text!r}")
    return json.loads(match.group(0))


def summarize_transcript(transcript: str) -> dict:
    """Call the local LLM and return {"summary": str, "action_items": [...]}"""
    prompt = PROMPT_TEMPLATE.format(transcript=transcript)
    response = ollama.chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0.2},
    )
    raw_text = response["message"]["content"]

    try:
        data = _extract_json(raw_text)
    except (ValueError, json.JSONDecodeError):
        # Fall back gracefully instead of crashing the whole request.
        data = {"summary": raw_text.strip(), "action_items": []}

    data.setdefault("summary", "")
    data.setdefault("action_items", [])
    return data
