"""Tests for Obsidian vault integration."""

import pytest
from datetime import date
from pathlib import Path
from unittest.mock import patch, MagicMock


class TestGenerateFrontmatter:
    """Tests for generate_frontmatter function."""

    def test_basic_frontmatter(self):
        """Generate basic frontmatter with date."""
        from obsidian import generate_frontmatter

        result = generate_frontmatter(
            entry_date=date(2025, 1, 15),
            image_names=["image1.jpg"]
        )

        assert "---" in result
        assert "date: 2025-01-15" in result
        assert "type: journal" in result
        assert "source: handwritten-ocr" in result

    def test_frontmatter_format(self):
        """Frontmatter starts and ends with ---."""
        from obsidian import generate_frontmatter

        result = generate_frontmatter(
            entry_date=date(2025, 1, 15),
            image_names=[]
        )

        lines = result.strip().split("\n")
        assert lines[0] == "---"
        assert lines[-1] == "---"


class TestFormatDateHeading:
    """Tests for format_date_heading function."""

    def test_format_january_date(self):
        """Format January date correctly."""
        from obsidian import format_date_heading

        result = format_date_heading(date(2025, 1, 15))

        assert result == "January 15, 2025"

    def test_format_december_date(self):
        """Format December date correctly."""
        from obsidian import format_date_heading

        result = format_date_heading(date(2024, 12, 25))

        assert result == "December 25, 2024"

    def test_format_single_digit_day(self):
        """Format single digit day correctly."""
        from obsidian import format_date_heading

        result = format_date_heading(date(2025, 3, 5))

        assert result == "March 05, 2025"


class TestSaveJournalEntry:
    """Tests for save_journal_entry function."""

    def test_creates_markdown_file(self, tmp_path):
        """Creates a markdown file in the journal folder."""
        from obsidian import save_journal_entry

        with patch('obsidian.settings') as mock_settings:
            mock_settings.journal_path = tmp_path / "journal"
            mock_settings.attachments_path = tmp_path / "attachments"

            result = save_journal_entry(
                date=date(2025, 1, 15),
                text="Today was a great day.",
                images=[("001", b"fake image bytes")]
            )

            assert result.exists()
            assert result.suffix == ".md"
            assert "2025-01-15" in result.name

    def test_file_content_structure(self, tmp_path):
        """Verify the structure of the saved file."""
        from obsidian import save_journal_entry

        with patch('obsidian.settings') as mock_settings:
            mock_settings.journal_path = tmp_path / "journal"
            mock_settings.attachments_path = tmp_path / "attachments"

            result = save_journal_entry(
                date=date(2025, 1, 15),
                text="Today was a great day.",
                images=[("001", b"fake image bytes")]
            )

            content = result.read_text()

            # Check frontmatter
            assert content.startswith("---")
            assert "date: 2025-01-15" in content
            assert "type: journal" in content

            # Check heading
            assert "# January 15, 2025" in content

            # Check body text
            assert "Today was a great day." in content

            # Check footer
            assert "Transcribed from handwritten entry" in content

            # Check image embed
            assert "![[journal-2025-01-15-001.jpg]]" in content

    def test_saves_images_to_attachments(self, tmp_path):
        """Saves images to the attachments folder."""
        from obsidian import save_journal_entry

        with patch('obsidian.settings') as mock_settings:
            mock_settings.journal_path = tmp_path / "journal"
            mock_settings.attachments_path = tmp_path / "attachments"

            save_journal_entry(
                date=date(2025, 1, 15),
                text="Text",
                images=[
                    ("001", b"image 1 bytes"),
                    ("002", b"image 2 bytes")
                ]
            )

            attachments = list((tmp_path / "attachments").glob("*.jpg"))
            assert len(attachments) == 2

            # Check image names
            image_names = [img.name for img in attachments]
            assert "journal-2025-01-15-001.jpg" in image_names
            assert "journal-2025-01-15-002.jpg" in image_names

    def test_handles_duplicate_dates(self, tmp_path):
        """Appends number when file for date already exists."""
        from obsidian import save_journal_entry

        with patch('obsidian.settings') as mock_settings:
            mock_settings.journal_path = tmp_path / "journal"
            mock_settings.attachments_path = tmp_path / "attachments"

            # Create first entry
            result1 = save_journal_entry(
                date=date(2025, 1, 15),
                text="First entry",
                images=[]
            )

            # Create second entry for same date
            result2 = save_journal_entry(
                date=date(2025, 1, 15),
                text="Second entry",
                images=[]
            )

            assert result1.name == "2025-01-15.md"
            assert result2.name == "2025-01-15-1.md"

            # Both files exist
            assert result1.exists()
            assert result2.exists()

    def test_creates_directories_if_missing(self, tmp_path):
        """Creates journal and attachments directories if they don't exist."""
        from obsidian import save_journal_entry

        journal_path = tmp_path / "vault" / "journal"
        attachments_path = tmp_path / "vault" / "attachments"

        # Directories don't exist yet
        assert not journal_path.exists()
        assert not attachments_path.exists()

        with patch('obsidian.settings') as mock_settings:
            mock_settings.journal_path = journal_path
            mock_settings.attachments_path = attachments_path

            save_journal_entry(
                date=date(2025, 1, 15),
                text="Text",
                images=[("001", b"bytes")]
            )

            # Now they exist
            assert journal_path.exists()
            assert attachments_path.exists()

    def test_multiple_images(self, tmp_path):
        """Handles multiple images correctly."""
        from obsidian import save_journal_entry

        with patch('obsidian.settings') as mock_settings:
            mock_settings.journal_path = tmp_path / "journal"
            mock_settings.attachments_path = tmp_path / "attachments"

            result = save_journal_entry(
                date=date(2025, 1, 15),
                text="Multi-page entry",
                images=[
                    ("000", b"page 1"),
                    ("001", b"page 2"),
                    ("002", b"page 3")
                ]
            )

            content = result.read_text()

            # All images embedded
            assert "![[journal-2025-01-15-000.jpg]]" in content
            assert "![[journal-2025-01-15-001.jpg]]" in content
            assert "![[journal-2025-01-15-002.jpg]]" in content


class TestGetExistingEntries:
    """Tests for get_existing_entries function."""

    def test_returns_recent_entries(self, tmp_path):
        """Returns list of recent entries."""
        from obsidian import get_existing_entries, save_journal_entry

        with patch('obsidian.settings') as mock_settings:
            mock_settings.journal_path = tmp_path / "journal"
            mock_settings.attachments_path = tmp_path / "attachments"

            # Create some entries
            save_journal_entry(date(2025, 1, 10), "Entry 1", [])
            save_journal_entry(date(2025, 1, 15), "Entry 2", [])

            entries = get_existing_entries(limit=10)

            assert len(entries) == 2
            # Most recent first
            assert entries[0]["date"] == "2025-01-15"
            assert entries[1]["date"] == "2025-01-10"

    def test_respects_limit(self, tmp_path):
        """Respects the limit parameter."""
        from obsidian import get_existing_entries, save_journal_entry

        with patch('obsidian.settings') as mock_settings:
            mock_settings.journal_path = tmp_path / "journal"
            mock_settings.attachments_path = tmp_path / "attachments"

            # Create 5 entries
            for i in range(5):
                save_journal_entry(date(2025, 1, i + 1), f"Entry {i}", [])

            entries = get_existing_entries(limit=3)

            assert len(entries) == 3

    def test_empty_vault(self, tmp_path):
        """Returns empty list for empty vault."""
        from obsidian import get_existing_entries

        with patch('obsidian.settings') as mock_settings:
            mock_settings.journal_path = tmp_path / "journal"
            mock_settings.attachments_path = tmp_path / "attachments"

            # Create directories but no files
            (tmp_path / "journal").mkdir(parents=True)

            entries = get_existing_entries()

            assert entries == []

    def test_includes_preview(self, tmp_path):
        """Includes preview of entry content."""
        from obsidian import get_existing_entries, save_journal_entry

        with patch('obsidian.settings') as mock_settings:
            mock_settings.journal_path = tmp_path / "journal"
            mock_settings.attachments_path = tmp_path / "attachments"

            save_journal_entry(
                date(2025, 1, 15),
                "This is the beginning of my journal entry text.",
                []
            )

            entries = get_existing_entries()

            assert len(entries) == 1
            assert "beginning of my journal" in entries[0]["preview"]


class TestEnsureVaultDirectories:
    """Tests for ensure_vault_directories function."""

    def test_creates_both_directories(self, tmp_path):
        """Creates both journal and attachments directories."""
        from obsidian import ensure_vault_directories

        journal_path = tmp_path / "journal"
        attachments_path = tmp_path / "attachments"

        with patch('obsidian.settings') as mock_settings:
            mock_settings.journal_path = journal_path
            mock_settings.attachments_path = attachments_path

            ensure_vault_directories()

            assert journal_path.exists()
            assert attachments_path.exists()

    def test_idempotent(self, tmp_path):
        """Can be called multiple times without error."""
        from obsidian import ensure_vault_directories

        with patch('obsidian.settings') as mock_settings:
            mock_settings.journal_path = tmp_path / "journal"
            mock_settings.attachments_path = tmp_path / "attachments"

            # Call multiple times
            ensure_vault_directories()
            ensure_vault_directories()
            ensure_vault_directories()

            # Still works
            assert (tmp_path / "journal").exists()
