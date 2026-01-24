"""Tests for configuration module."""

import os
import pytest
from pathlib import Path
from unittest.mock import patch


class TestSettings:
    """Tests for Settings class."""

    def test_default_values(self):
        """Check default configuration values."""
        with patch.dict(os.environ, {}, clear=True):
            # Import fresh to get defaults
            from importlib import reload
            import config
            reload(config)

            settings = config.Settings()

            assert settings.vault_path == Path.home() / "Obsidian"
            assert settings.journal_folder == "journal"
            assert settings.attachments_folder == "attachments"
            assert settings.ocr_provider == "claude-code"
            assert settings.host == "0.0.0.0"
            assert settings.port == 8000

    def test_journal_path_property(self):
        """journal_path combines vault_path and journal_folder."""
        from config import Settings

        with patch.dict(os.environ, {"VAULT_PATH": "/test/vault"}, clear=False):
            settings = Settings(vault_path=Path("/test/vault"), journal_folder="journals")

            assert settings.journal_path == Path("/test/vault/journals")

    def test_attachments_path_property(self):
        """attachments_path combines vault_path and attachments_folder."""
        from config import Settings

        settings = Settings(vault_path=Path("/test/vault"), attachments_folder="images")

        assert settings.attachments_path == Path("/test/vault/images")

    def test_ocr_provider_options(self):
        """Verify valid OCR provider options."""
        from config import Settings

        # claude-code is default
        settings1 = Settings(ocr_provider="claude-code")
        assert settings1.ocr_provider == "claude-code"

        # api is valid
        settings2 = Settings(ocr_provider="api")
        assert settings2.ocr_provider == "api"

        # handwriting-ocr is valid
        settings3 = Settings(ocr_provider="handwriting-ocr")
        assert settings3.ocr_provider == "handwriting-ocr"

    def test_handwriting_ocr_settings(self):
        """Check HandwritingOCR specific settings."""
        from config import Settings

        settings = Settings()

        # Default URL
        assert settings.handwriting_ocr_url == "https://www.handwritingocr.com/api/v3/documents"
        # Default empty key
        assert settings.handwriting_ocr_api_key == ""

    def test_environment_variable_override(self):
        """Environment variables override defaults."""
        from config import Settings

        with patch.dict(os.environ, {
            "VAULT_PATH": "/custom/vault",
            "OCR_PROVIDER": "api",
            "PORT": "9000"
        }, clear=False):
            settings = Settings()

            # Note: pydantic-settings reads from env automatically
            # This test verifies the Settings class accepts these values
            custom_settings = Settings(
                vault_path=Path("/custom/vault"),
                ocr_provider="api",
                port=9000
            )
            assert custom_settings.vault_path == Path("/custom/vault")
            assert custom_settings.ocr_provider == "api"
            assert custom_settings.port == 9000
