"""Obsidian vault integration for saving journal entries."""

from datetime import date
from pathlib import Path
from typing import Optional

from config import settings


def ensure_vault_directories():
    """Ensure journal and attachments directories exist in vault."""
    settings.journal_path.mkdir(parents=True, exist_ok=True)
    settings.attachments_path.mkdir(parents=True, exist_ok=True)


def generate_frontmatter(
    entry_date: date,
    image_names: list[str],
) -> str:
    """Generate YAML frontmatter for the journal entry."""
    lines = ["---"]
    lines.append(f"date: {entry_date.isoformat()}")
    lines.append("type: journal")
    lines.append("source: handwritten-ocr")
    lines.append("---")
    return "\n".join(lines)


def format_date_heading(entry_date: date) -> str:
    """Format the date as a human-readable heading."""
    return entry_date.strftime("%B %d, %Y")  # e.g., "January 22, 2025"


def save_journal_entry(
    date: date,
    text: str,
    images: list[tuple[str, bytes]],
) -> Path:
    """
    Save a journal entry to the Obsidian vault.

    Args:
        date: The date of the journal entry
        text: The transcribed and cleaned text
        images: List of (suffix, image_bytes) tuples

    Returns:
        Path to the created markdown file
    """
    ensure_vault_directories()

    date_str = date.isoformat()

    # Save images and collect filenames
    image_names = []
    for suffix, img_bytes in images:
        image_name = f"journal-{date_str}-{suffix}.jpg"
        image_path = settings.attachments_path / image_name
        image_path.write_bytes(img_bytes)
        image_names.append(image_name)

    # Build the markdown content
    frontmatter = generate_frontmatter(date, image_names)
    heading = format_date_heading(date)

    content_parts = [
        frontmatter,
        "",
        f"# {heading}",
        "",
        text,
        "",
        "---",
        "",
        "*Transcribed from handwritten entry*",
        "",
    ]

    # Add image embeds
    for image_name in image_names:
        content_parts.append(f"![[{image_name}]]")
        content_parts.append("")

    content = "\n".join(content_parts)

    # Determine the file path
    # If a file for this date already exists, append a number
    base_path = settings.journal_path / f"{date_str}.md"
    file_path = base_path

    counter = 1
    while file_path.exists():
        file_path = settings.journal_path / f"{date_str}-{counter}.md"
        counter += 1

    # Write the file
    file_path.write_text(content, encoding="utf-8")

    return file_path


def get_existing_entries(limit: int = 10) -> list[dict]:
    """
    Get a list of recent journal entries.

    Returns:
        List of dicts with 'date', 'path', and 'preview' keys
    """
    ensure_vault_directories()

    entries = []
    for md_file in sorted(settings.journal_path.glob("*.md"), reverse=True)[:limit]:
        content = md_file.read_text(encoding="utf-8")

        # Extract date from filename
        date_str = md_file.stem.split("-")[0:3]
        if len(date_str) >= 3:
            date_str = "-".join(date_str[:3])
        else:
            date_str = md_file.stem

        # Get preview (first 100 chars after frontmatter)
        preview = ""
        if "---" in content:
            parts = content.split("---", 2)
            if len(parts) >= 3:
                body = parts[2].strip()
                # Skip the heading
                lines = body.split("\n")
                for line in lines:
                    if line and not line.startswith("#"):
                        preview = line[:100]
                        break

        entries.append(
            {
                "date": date_str,
                "path": str(md_file),
                "preview": preview,
            }
        )

    return entries
