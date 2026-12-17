import base64
import json
import os
import urllib.error
import urllib.request
from io import BytesIO

from django.conf import settings
from PIL import Image, ImageOps

PROMPT = """You are an experienced teacher marking a student's handwritten exam paper.
The image shows the paper with the student's handwritten answers.

First, identify the SUBJECT of the paper from its content (for example Mathematics, English,
Science, Biology, Chemistry, Physics, Social Studies, Geography, History, Religious Education).
If you are not sure, give your best guess and set subject_confident to false.

Then, for EVERY question visible on the page:
1. Read the printed question and the student's handwritten answer.
2. Decide whether the answer is correct. Use the marking guide below if one is given;
   otherwise work out the correct answer yourself from the question and any table or text on the page.
3. Give marks (1 per question unless the paper shows a different mark allocation).
4. Give a short, kind reason in feedback.
5. Estimate y_position: where the student's answer sits vertically on the page, as a number
   from 0.0 (very top) to 1.0 (very bottom).

If handwriting is unclear, say so in the feedback and mark only what you can read.

Reply with ONLY valid JSON, no other text, in this exact shape:
{"subject": "Mathematics", "subject_confident": true,
 "answers": [{"number": 1, "question": "...", "student_answer": "...", "is_correct": true,
 "marks_awarded": 1, "marks_available": 1, "feedback": "...", "y_position": 0.25}]}

Marking guide (may be empty):
"""


def mark_paper(image_path, marking_guide=""):
    """
    The ONLY function that talks to an AI.
    Returns a dict:
    {
        "subject": "Mathematics",
        "subject_confident": True,
        "answers": [ {number, question, student_answer, is_correct,
                      marks_awarded, marks_available, feedback, y_position}, ... ]
    }
    """
    provider = getattr(settings, "AI_PROVIDER", "demo")

    if provider == "demo":
        return _demo_marker()
    if provider == "claude":
        return _claude_marker(image_path, marking_guide)

    raise NotImplementedError(f"AI provider '{provider}' is not connected yet.")


def _claude_marker(image_path, marking_guide):
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set. See the setup steps.")

    # Shrink the photo so the upload stays small and fast.
    img = Image.open(image_path)
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((1800, 1800))
    buffer = BytesIO()
    img.save(buffer, "JPEG", quality=85)
    image_b64 = base64.b64encode(buffer.getvalue()).decode()

    body = {
        "model": "claude-sonnet-5-5",
        "max_tokens": 4000,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image",
                 "source": {"type": "base64", "media_type": "image/jpeg", "data": image_b64}},
                {"type": "text", "text": PROMPT + (marking_guide or "(none)")},
            ],
        }],
    }

    request = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(body).encode(),
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.loads(response.read())
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"AI service error {error.code}: {error.read().decode()[:300]}")

    text = "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
    text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()

    try:
        parsed = json.loads(text)
        return {
            "subject": str(parsed.get("subject", "")).strip(),
            "subject_confident": bool(parsed.get("subject_confident", False)),
            "answers": parsed["answers"],
        }
    except (ValueError, KeyError, AttributeError):
        raise RuntimeError("The AI reply could not be understood. Please try again.")


def _demo_marker():
    """Fake results so the rest of the app can be tested without an AI."""
    return {
        "subject": "Mathematics",
        "subject_confident": False,  # shows the "please confirm the subject" box
        "answers": [
            {"number": 1, "question": "Demo question 1", "student_answer": "Demo answer",
             "is_correct": True, "marks_awarded": 1, "marks_available": 1,
             "feedback": "Demo result, not real marking.", "y_position": 0.2},
            {"number": 2, "question": "Demo question 2", "student_answer": "Demo answer",
             "is_correct": False, "marks_awarded": 0, "marks_available": 1,
             "feedback": "Demo result, not real marking.", "y_position": 0.4},
            {"number": 3, "question": "Demo question 3", "student_answer": "Demo answer",
             "is_correct": True, "marks_awarded": 1, "marks_available": 1,
             "feedback": "Demo result, not real marking.", "y_position": 0.6},
        ],
    }