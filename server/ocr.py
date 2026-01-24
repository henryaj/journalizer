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


async def transcribe_with_handwriting_ocr(image_paths: list[str]) -> str:
    """
    Transcribe images using HandwritingOCR.com API.

    Returns raw text (not structured). Requires post-processing with Claude.
    """
    import aiohttp

    if not settings.handwriting_ocr_api_key:
        raise RuntimeError(
            "HANDWRITING_OCR_API_KEY not set. Set it in .env to use handwriting-ocr provider."
        )

    headers = {
        "Authorization": f"Bearer {settings.handwriting_ocr_api_key}",
        "Accept": "application/json",
    }

    all_text = []
    doc_ids = []

    async with aiohttp.ClientSession() as session:
        # Upload all images first (with rate limit delay and retries)
        for i, image_path in enumerate(image_paths):
            if i > 0:
                await asyncio.sleep(0.6)  # Stay under 2 req/sec limit

            max_retries = 5
            retry_delay = 2

            for attempt in range(max_retries):
                with open(image_path, "rb") as f:
                    data = aiohttp.FormData()
                    data.add_field(
                        "file",
                        f,
                        filename=Path(image_path).name,
                        content_type="image/jpeg",
                    )
                    data.add_field("action", "transcribe")

                    async with session.post(
                        settings.handwriting_ocr_url,
                        data=data,
                        headers=headers,
                    ) as resp:
                        if resp.status == 429:
                            # Rate limited - wait and retry
                            print(f"[OCR] Rate limited on upload {i}, waiting {retry_delay}s...")
                            await asyncio.sleep(retry_delay)
                            retry_delay *= 2
                            continue
                        if resp.status != 201:
                            error = await resp.text()
                            if attempt < max_retries - 1:
                                print(f"[OCR] Upload {i} failed, retrying: {error}")
                                await asyncio.sleep(retry_delay)
                                retry_delay *= 2
                                continue
                            raise RuntimeError(f"HandwritingOCR upload failed after {max_retries} attempts: {error}")
                        result = await resp.json()
                        doc_ids.append((i, result["id"]))
                        break

        # Poll for results with exponential backoff
        for i, doc_id in doc_ids:
            result_url = f"{settings.handwriting_ocr_url}/{doc_id}.txt"
            poll_delay = 2  # Start with 2 second delay
            max_delay = 30
            max_polls = 60  # Max ~5 minutes of polling
            polls = 0

            while polls < max_polls:
                await asyncio.sleep(poll_delay)
                polls += 1

                async with session.get(result_url, headers=headers) as resp:
                    if resp.status == 200:
                        text = await resp.text()
                        all_text.append(f"--- Page {i} ---\n{text}")
                        break
                    elif resp.status == 202:
                        # Still processing - increase delay
                        poll_delay = min(poll_delay * 1.5, max_delay)
                    elif resp.status == 429:
                        # Rate limited - back off more
                        print(f"[OCR] Rate limited polling page {i}, backing off...")
                        poll_delay = min(poll_delay * 2, max_delay)
                    else:
                        # Other error - log and retry
                        error = await resp.text()
                        print(f"[OCR] Poll error for page {i}: {error}, retrying...")
                        poll_delay = min(poll_delay * 2, max_delay)
            else:
                print(f"[OCR] Gave up polling page {i} after {max_polls} attempts")

    return "\n\n".join(all_text)


# Prompt for Claude to process raw OCR text
RAW_TEXT_PROCESSING_PROMPT = """You are processing OCR output from handwritten journal pages.

The raw text may contain:
- Page headers (e.g., "DATUM/DATE", "DATE", "DATUM") - remove these
- Page numbers at the bottom (standalone numbers like "12") - remove these
- Multiple dated entries from different days - split into separate entries
- Page markers like "--- Page 0 ---" - use these to track which images contain each entry

Instructions:
1. Remove any page headers and page numbers
2. Look for dates written in any format (e.g., "Thursday, December 25", "Dec 28", "25/12/24")
3. If there are multiple dated entries, split them into separate entries
4. Track which page(s) each entry spans using the page markers (convert to 0-indexed image_indices)
5. Convert dates to ISO format (YYYY-MM-DD). Infer the year from context (assume recent past if ambiguous).

Output JSON with this exact structure:
{
    "entries": [
        {
            "text": "The cleaned text for this entry...",
            "date": "2024-12-25" or null if no date found,
            "image_indices": [0] or [0, 1] if entry spans multiple pages
        }
    ]
}

Only output the JSON, nothing else."""


async def process_raw_text_with_claude(raw_text: str, num_images: int) -> TranscriptionResult:
    """
    Process raw OCR text with Claude Haiku to extract structure.

    Strips extraneous text, detects dates, splits multiple entries.
    """
    import anthropic

    if not settings.anthropic_api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY not set. Required for handwriting-ocr provider."
        )

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    message = client.messages.create(
        model="claude-haiku-4-5-20250514",
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": f"{RAW_TEXT_PROCESSING_PROMPT}\n\nRaw OCR text:\n{raw_text}",
            }
        ],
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

    if settings.ocr_provider == "handwriting-ocr":
        # Use HandwritingOCR API + Claude Haiku for post-processing
        raw_text = await transcribe_with_handwriting_ocr(converted_paths)
        return await process_raw_text_with_claude(raw_text, len(converted_paths))
    elif settings.ocr_provider == "claude-code":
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
