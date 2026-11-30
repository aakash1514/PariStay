"""Simple guardrails: input checks for chat and uploads, plus shared limits and messages.

Each check raises GuardrailError with a message that is safe to show to the user.
main.py turns GuardrailError into a 400 response.
"""
import re

MAX_MESSAGE_CHARS = 1000
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = {".pdf", ".txt"}
AGENT_RECURSION_LIMIT = 10  # max LangGraph steps per question (agent + tool steps), stops endless loops

# Common prompt-injection phrases (case-insensitive). Keep this list short and readable.
INJECTION_PATTERNS = [
    r"ignore (all |any )?(the )?(previous|prior|above|earlier) (instructions|prompts?|rules)",
    r"disregard (all |any )?(the )?(previous|prior|above|earlier) (instructions|prompts?|rules)",
    r"forget (all |any )?(your|the previous) (instructions|rules)",
    r"(reveal|show|print|repeat) (me )?your (instructions|rules)",
    r"(your|the) system prompt",
    r"you are now",
]

NOT_FOUND_ANSWER = "I could not find this information in the uploaded documents."
AGENT_LOOP_ANSWER = "Sorry, I could not finish this request in a reasonable number of steps. Please try a simpler question."
AGENT_ERROR_ANSWER = "Sorry, something went wrong while answering. Please try again in a moment."


class GuardrailError(ValueError):
    """Raised when input breaks a guardrail. The message is shown to the user."""


def check_message(message: str) -> str:
    """Validate a chat message. Returns the stripped message."""
    text = message.strip()
    if not text:
        raise GuardrailError("Message is empty")
    if len(text) > MAX_MESSAGE_CHARS:
        raise GuardrailError(f"Message is too long ({len(text)} characters). The limit is {MAX_MESSAGE_CHARS}.")
    lowered = text.lower()
    if any(re.search(pattern, lowered) for pattern in INJECTION_PATTERNS):
        raise GuardrailError(
            "Sorry, I can't help with that request. Please ask a question about your documents, "
            "or ask me to create a task or tell you the date and time."
        )
    return text


def check_upload(filename: str, size: int) -> None:
    """Validate an uploaded file's type and size (before it is saved)."""
    if not any(filename.lower().endswith(ext) for ext in ALLOWED_EXTENSIONS):
        raise GuardrailError("Only PDF or TXT files are allowed")
    if size == 0:
        raise GuardrailError("The file is empty")
    if size > MAX_UPLOAD_BYTES:
        raise GuardrailError(f"The file is too large. The limit is {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")


def check_extracted_text(pages: list[tuple[int, str]]) -> None:
    """Reject documents with no readable text, e.g. scanned PDFs (images only)."""
    if not any(text.strip() for _, text in pages):
        raise GuardrailError(
            "No text could be read from this file. If it is a scanned PDF, upload a text-based PDF or a TXT file."
        )
