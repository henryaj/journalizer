"""OCR module using Claude Vision (via Claude Code CLI or API)."""

import asyncio
import base64
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from PIL import Image
import pillow_heif

from config import settings

# Register HEIF opener with Pillow
pillow_heif.register_heif_opener()

# Prompt for Claude to transcribe handwritten journal entries
TRANSCRIPTION_PROMPT = """Transcribe this handwritten journal entry (or entries).

The images are numbered starting from 0 (first image is 0, second is 1, etc.).

Instructions:
- Transcribe the handwritten text as accurately as possible
- Fix obvious spelling and grammar errors while preserving the author's voice
- Structure into clear paragraphs
- Look for dates written on the pages (top, header, margin, etc.)
- If there are MULTIPLE dated entries (e.g., different days), separate them into individual entries
- Track which image(s) contain each entry using the image numbers

Output your response as JSON with this exact structure - an array of entries:
{
    "entries": [
        {
            "text": "The transcribed and cleaned text for this entry...",
            "date": "2025-01-22" or null if no date found,
            "image_indices": [0] or [0, 1] if entry spans multiple images
        }
    ]
}

Guidelines for image_indices:
- If an entry is fully contained in one image, use that image's index: [0]
- If an entry spans multiple consecutive images, list all: [0, 1]
- If a single image contains multiple entries, each entry lists that image index

If all the text is from a single entry (same date or no dates), return a single entry in the array.
If there are multiple dated entries, return multiple entries in the array.

Only output the JSON, nothing else."""


from pydantic import BaseModel, computed_field


class JournalEntry(BaseModel):
    """A single journal entry."""

    text: str
    date: Optional[str] = None
    date_detected: bool = False
    tags: list[str] = []
    image_indices: list[int] = []  # Which images contain this entry (0-indexed)


class TranscriptionResult(BaseModel):
    """Result from OCR transcription - may contain multiple entries."""

    entries: list[JournalEntry] = []

    # For backwards compatibility - returns first entry's fields (serialized to JSON)
    @computed_field
    @property
    def text(self) -> str:
        return self.entries[0].text if self.entries else ""

    @computed_field
    @property
    def date(self) -> Optional[str]:
        return self.entries[0].date if self.entries else None

    @computed_field
    @property
    def date_detected(self) -> bool:
        return self.entries[0].date_detected if self.entries else False

    @computed_field
    @property
    def tags(self) -> list[str]:
        return self.entries[0].tags if self.entries else []

    @computed_field
    @property
    def needs_date(self) -> bool:
        """Check if any entry needs a date."""
        return any(not e.date_detected for e in self.entries)


def parse_claude_response(response: str) -> TranscriptionResult:
    """Parse Claude's JSON response into a TranscriptionResult."""
    # Try to extract JSON from the response
    try:
        # First try direct JSON parse
        data = json.loads(response.strip())
    except json.JSONDecodeError:
        # Try to find JSON in the response
        json_match = re.search(r"\{[\s\S]*\}", response)
        if json_match:
            try:
                data = json.loads(json_match.group())
            except json.JSONDecodeError:
                # Fallback: treat entire response as text
                return TranscriptionResult(
                    entries=[JournalEntry(text=response.strip())]
                )
        else:
            return TranscriptionResult(
                entries=[JournalEntry(text=response.strip())]
            )

    # Handle new format with entries array
    if "entries" in data:
        entries = []
        for entry_data in data["entries"]:
            date = entry_data.get("date")
            entries.append(JournalEntry(
                text=entry_data.get("text", ""),
                date=date,
                date_detected=date is not None,
                tags=entry_data.get("tags", []),
                image_indices=entry_data.get("image_indices", []),
            ))
        return TranscriptionResult(entries=entries)

    # Handle old format (single entry) for backwards compatibility
    date = data.get("date")
    return TranscriptionResult(
        entries=[JournalEntry(
            text=data.get("text", response),
            date=date,
            date_detected=date is not None,
            tags=data.get("tags", []),
        )]
    )


def convert_to_jpeg(image_path: str) -> str:
    """Convert image to JPEG if needed (e.g., HEIC files)."""
    path = Path(image_path)
    suffix = path.suffix.lower()

    if suffix in [".heic", ".heif"]:
        # Convert HEIC to JPEG
        img = Image.open(image_path)
        jpeg_path = tempfile.NamedTemporaryFile(
            suffix=".jpg", delete=False, prefix="converted_"
        ).name
        img.convert("RGB").save(jpeg_path, "JPEG", quality=90)
        return jpeg_path

    return image_path


async def transcribe_with_claude_code(image_paths: list[str]) -> TranscriptionResult:
    """
    Transcribe images using Claude Code CLI (claude -p).

    This uses your Claude Code subscription allowance.
    """
    # Build prompt that includes file paths for Claude to read
    image_refs = "\n".join([f"- {path}" for path in image_paths])

    prompt = f"""Please read the following image file(s) and transcribe the handwritten journal entry:

{image_refs}

{TRANSCRIPTION_PROMPT}"""

    cmd = [
        "claude",
        "-p",  # Print mode (non-interactive)
        "--model",
        settings.claude_model,
        "--output-format",
        "text",
        "--allowedTools",
        "Read",
    ]

    # Run the command, passing prompt via stdin
    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    stdout, stderr = await process.communicate(input=prompt.encode())

    if process.returncode != 0:
        error_msg = stderr.decode() if stderr else "Unknown error"
        raise RuntimeError(f"Claude Code CLI failed: {error_msg}")

    response = stdout.decode().strip()
    return parse_claude_response(response)


async def transcribe_with_api(image_paths: list[str]) -> TranscriptionResult:
    """
    Transcribe images using Claude API directly.

    Requires ANTHROPIC_API_KEY in environment.
    """
    import anthropic

    if not settings.anthropic_api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY not set. Either set it in .env or use claude-code provider."
        )

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    # Build content with images
    content = []
    for path in image_paths:
        with open(path, "rb") as f:
            image_data = base64.standard_b64encode(f.read()).decode("utf-8")

        # Determine media type
        suffix = Path(path).suffix.lower()
        media_type = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".gif": "image/gif",
            ".webp": "image/webp",
        }.get(suffix, "image/jpeg")

        content.append(
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": media_type,
                    "data": image_data,
                },
            }
        )

    content.append({"type": "text", "text": TRANSCRIPTION_PROMPT})

    # Call the API
    message = client.messages.create(
        model=settings.claude_api_model,
        max_tokens=4096,
        messages=[{"role": "user", "content": content}],
    )

    response = message.content[0].text
    return parse_claude_response(response)


async def transcribe_image(image_paths: list[str]) -> TranscriptionResult:
    """
    Transcribe handwritten journal images using configured provider.

    Args:
        image_paths: List of paths to image files

    Returns:
        TranscriptionResult with text, date (if detected), and tags
    """
    # Convert HEIC/HEIF images to JPEG
    converted_paths = [convert_to_jpeg(p) for p in image_paths]

    if settings.ocr_provider == "claude-code":
        try:
            return await transcribe_with_claude_code(converted_paths)
        except Exception as e:
            # If claude-code fails and we have an API key, fall back to API
            if settings.anthropic_api_key:
                print(f"Claude Code CLI failed ({e}), falling back to API...")
                return await transcribe_with_api(converted_paths)
            raise
    else:
        return await transcribe_with_api(converted_paths)
