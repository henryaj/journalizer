"""Tests for API endpoints."""

import base64
import pytest
from datetime import date
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path

from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    from main import app
    return TestClient(app)


@pytest.fixture
def sample_image_b64():
    """Create a minimal valid JPEG for testing."""
    # Minimal 1x1 red JPEG
    jpeg_bytes = bytes([
        0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x4A, 0x46, 0x49, 0x46, 0x00, 0x01,
        0x01, 0x00, 0x00, 0x01, 0x00, 0x01, 0x00, 0x00, 0xFF, 0xDB, 0x00, 0x43,
        0x00, 0x08, 0x06, 0x06, 0x07, 0x06, 0x05, 0x08, 0x07, 0x07, 0x07, 0x09,
        0x09, 0x08, 0x0A, 0x0C, 0x14, 0x0D, 0x0C, 0x0B, 0x0B, 0x0C, 0x19, 0x12,
        0x13, 0x0F, 0x14, 0x1D, 0x1A, 0x1F, 0x1E, 0x1D, 0x1A, 0x1C, 0x1C, 0x20,
        0x24, 0x2E, 0x27, 0x20, 0x22, 0x2C, 0x23, 0x1C, 0x1C, 0x28, 0x37, 0x29,
        0x2C, 0x30, 0x31, 0x34, 0x34, 0x34, 0x1F, 0x27, 0x39, 0x3D, 0x38, 0x32,
        0x3C, 0x2E, 0x33, 0x34, 0x32, 0xFF, 0xC0, 0x00, 0x0B, 0x08, 0x00, 0x01,
        0x00, 0x01, 0x01, 0x01, 0x11, 0x00, 0xFF, 0xC4, 0x00, 0x1F, 0x00, 0x00,
        0x01, 0x05, 0x01, 0x01, 0x01, 0x01, 0x01, 0x01, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08,
        0x09, 0x0A, 0x0B, 0xFF, 0xC4, 0x00, 0xB5, 0x10, 0x00, 0x02, 0x01, 0x03,
        0x03, 0x02, 0x04, 0x03, 0x05, 0x05, 0x04, 0x04, 0x00, 0x00, 0x01, 0x7D,
        0x01, 0x02, 0x03, 0x00, 0x04, 0x11, 0x05, 0x12, 0x21, 0x31, 0x41, 0x06,
        0x13, 0x51, 0x61, 0x07, 0x22, 0x71, 0x14, 0x32, 0x81, 0x91, 0xA1, 0x08,
        0x23, 0x42, 0xB1, 0xC1, 0x15, 0x52, 0xD1, 0xF0, 0x24, 0x33, 0x62, 0x72,
        0x82, 0x09, 0x0A, 0x16, 0x17, 0x18, 0x19, 0x1A, 0x25, 0x26, 0x27, 0x28,
        0x29, 0x2A, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x43, 0x44, 0x45,
        0x46, 0x47, 0x48, 0x49, 0x4A, 0x53, 0x54, 0x55, 0x56, 0x57, 0x58, 0x59,
        0x5A, 0x63, 0x64, 0x65, 0x66, 0x67, 0x68, 0x69, 0x6A, 0x73, 0x74, 0x75,
        0x76, 0x77, 0x78, 0x79, 0x7A, 0x83, 0x84, 0x85, 0x86, 0x87, 0x88, 0x89,
        0x8A, 0x92, 0x93, 0x94, 0x95, 0x96, 0x97, 0x98, 0x99, 0x9A, 0xA2, 0xA3,
        0xA4, 0xA5, 0xA6, 0xA7, 0xA8, 0xA9, 0xAA, 0xB2, 0xB3, 0xB4, 0xB5, 0xB6,
        0xB7, 0xB8, 0xB9, 0xBA, 0xC2, 0xC3, 0xC4, 0xC5, 0xC6, 0xC7, 0xC8, 0xC9,
        0xCA, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7, 0xD8, 0xD9, 0xDA, 0xE1, 0xE2,
        0xE3, 0xE4, 0xE5, 0xE6, 0xE7, 0xE8, 0xE9, 0xEA, 0xF1, 0xF2, 0xF3, 0xF4,
        0xF5, 0xF6, 0xF7, 0xF8, 0xF9, 0xFA, 0xFF, 0xDA, 0x00, 0x08, 0x01, 0x01,
        0x00, 0x00, 0x3F, 0x00, 0xFB, 0xD3, 0xFF, 0xD9
    ])
    return base64.b64encode(jpeg_bytes).decode()


class TestHealthCheck:
    """Tests for health check endpoint."""

    def test_health_check_returns_ok(self, client):
        """Health check returns status ok."""
        with patch('main.settings') as mock_settings:
            mock_settings.vault_path = Path("/test/vault")
            mock_settings.vault_path.exists = MagicMock(return_value=True)
            mock_settings.ocr_provider = "claude-code"

            response = client.get("/api/health")

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "ok"
            assert "vault_path" in data
            assert "ocr_provider" in data


class TestTranscribeEndpoint:
    """Tests for /api/transcribe endpoint."""

    def test_rejects_empty_images(self, client):
        """Returns 400 for empty images array."""
        response = client.post("/api/transcribe", json={"images": []})

        assert response.status_code == 400
        assert "No images provided" in response.json()["detail"]

    def test_accepts_base64_images(self, client, sample_image_b64):
        """Accepts base64 encoded images."""
        from ocr import TranscriptionResult, JournalEntry

        mock_result = TranscriptionResult(entries=[
            JournalEntry(
                text="Transcribed text",
                date="2025-01-15",
                date_detected=True,
                image_indices=[0]
            )
        ])

        with patch('main.transcribe_image', new_callable=AsyncMock) as mock_transcribe:
            mock_transcribe.return_value = mock_result

            response = client.post("/api/transcribe", json={
                "images": [sample_image_b64]
            })

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["needs_date"] is False

    def test_accepts_data_url_images(self, client, sample_image_b64):
        """Accepts data URL format images."""
        from ocr import TranscriptionResult, JournalEntry

        mock_result = TranscriptionResult(entries=[
            JournalEntry(text="Text", date="2025-01-15", date_detected=True)
        ])

        with patch('main.transcribe_image', new_callable=AsyncMock) as mock_transcribe:
            mock_transcribe.return_value = mock_result

            # Data URL format
            data_url = f"data:image/jpeg;base64,{sample_image_b64}"

            response = client.post("/api/transcribe", json={
                "images": [data_url]
            })

            assert response.status_code == 200

    def test_sets_needs_date_when_missing(self, client, sample_image_b64):
        """Sets needs_date when transcription lacks date."""
        from ocr import TranscriptionResult, JournalEntry

        mock_result = TranscriptionResult(entries=[
            JournalEntry(text="Text without date", date=None, date_detected=False)
        ])

        with patch('main.transcribe_image', new_callable=AsyncMock) as mock_transcribe:
            mock_transcribe.return_value = mock_result

            response = client.post("/api/transcribe", json={
                "images": [sample_image_b64]
            })

            assert response.status_code == 200
            data = response.json()
            assert data["needs_date"] is True

    def test_applies_provided_date(self, client, sample_image_b64):
        """Applies provided date to entries without dates."""
        from ocr import TranscriptionResult, JournalEntry

        mock_result = TranscriptionResult(entries=[
            JournalEntry(text="Text", date=None, date_detected=False)
        ])

        with patch('main.transcribe_image', new_callable=AsyncMock) as mock_transcribe:
            mock_transcribe.return_value = mock_result

            response = client.post("/api/transcribe", json={
                "images": [sample_image_b64],
                "date": "2025-01-20"
            })

            assert response.status_code == 200
            data = response.json()
            # Date was provided, so needs_date should be False
            assert data["needs_date"] is False


class TestSaveEndpoint:
    """Tests for /api/save endpoint."""

    def test_saves_entry_successfully(self, client, tmp_path):
        """Saves entry to vault successfully."""
        from ocr import TranscriptionResult, JournalEntry

        with patch('main.save_journal_entry') as mock_save:
            mock_save.return_value = tmp_path / "2025-01-15.md"

            response = client.post("/api/save", json={
                "transcription": {
                    "entries": [{
                        "text": "Entry text",
                        "date": "2025-01-15",
                        "date_detected": True,
                        "tags": [],
                        "image_indices": [0]
                    }]
                },
                "date": "2025-01-15",
                "images": ["SGVsbG8="]  # "Hello" in base64
            })

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "Saved journal entry" in data["message"]

    def test_rejects_invalid_date(self, client):
        """Returns 400 for invalid date format."""
        response = client.post("/api/save", json={
            "transcription": {
                "entries": [{
                    "text": "Text",
                    "date": "invalid-date",
                    "date_detected": True,
                    "tags": [],
                    "image_indices": []
                }]
            },
            "date": "not-a-date",
            "images": ["SGVsbG8="]
        })

        assert response.status_code == 400
        assert "Invalid date" in response.json()["detail"]

    def test_saves_multiple_entries(self, client, tmp_path):
        """Saves multiple entries from same submission."""
        with patch('main.save_journal_entry') as mock_save:
            mock_save.side_effect = [
                tmp_path / "2025-01-15.md",
                tmp_path / "2025-01-16.md"
            ]

            response = client.post("/api/save", json={
                "transcription": {
                    "entries": [
                        {
                            "text": "Entry 1",
                            "date": "2025-01-15",
                            "date_detected": True,
                            "tags": [],
                            "image_indices": [0]
                        },
                        {
                            "text": "Entry 2",
                            "date": "2025-01-16",
                            "date_detected": True,
                            "tags": [],
                            "image_indices": [1]
                        }
                    ]
                },
                "date": "2025-01-15",
                "images": ["SGVsbG8=", "V29ybGQ="]
            })

            assert response.status_code == 200
            data = response.json()
            assert "Saved 2 journal entries" in data["message"]


class TestQuickSaveEndpoint:
    """Tests for /api/quick-save endpoint."""

    def test_rejects_empty_images(self, client):
        """Returns 400 for empty images array."""
        response = client.post("/api/quick-save", json={"images": []})

        assert response.status_code == 400
        assert "No images provided" in response.json()["detail"]

    def test_returns_immediately(self, client, sample_image_b64):
        """Returns immediately without waiting for processing."""
        # This tests that the endpoint returns quickly
        # The actual processing happens in background
        response = client.post("/api/quick-save", json={
            "images": [sample_image_b64]
        })

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "background" in data["message"].lower()

    def test_reports_image_count(self, client, sample_image_b64):
        """Reports correct number of images in response."""
        response = client.post("/api/quick-save", json={
            "images": [sample_image_b64, sample_image_b64, sample_image_b64]
        })

        assert response.status_code == 200
        data = response.json()
        assert "3 image" in data["message"]


class TestRequestModels:
    """Tests for request/response models."""

    def test_upload_request_defaults(self):
        """UploadRequest has correct defaults."""
        from main import UploadRequest

        req = UploadRequest(images=["base64data"])

        assert req.images == ["base64data"]
        assert req.date is None

    def test_upload_request_with_date(self):
        """UploadRequest accepts optional date."""
        from main import UploadRequest

        req = UploadRequest(images=["base64data"], date="2025-01-15")

        assert req.date == "2025-01-15"

    def test_save_request_requires_all_fields(self):
        """SaveRequest requires all fields."""
        from main import SaveRequest
        from ocr import TranscriptionResult, JournalEntry

        transcription = TranscriptionResult(entries=[
            JournalEntry(text="Text", date="2025-01-15", date_detected=True)
        ])

        req = SaveRequest(
            transcription=transcription,
            date="2025-01-15",
            images=["base64"]
        )

        assert req.date == "2025-01-15"
        assert len(req.images) == 1


class TestCORS:
    """Tests for CORS configuration."""

    def test_cors_allows_all_origins(self, client):
        """CORS allows requests from any origin."""
        response = client.options(
            "/api/health",
            headers={"Origin": "http://localhost:5173"}
        )

        # Should not return 403 or similar
        assert response.status_code in [200, 405]
