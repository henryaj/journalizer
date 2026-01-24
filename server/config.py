"""Configuration for Journalizer server."""

import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""

    # Obsidian vault configuration
    vault_path: Path = Path.home() / "Obsidian"
    journal_folder: str = "journal"
    attachments_folder: str = "attachments"

    # OCR provider: "claude-code", "api", or "handwriting-ocr"
    ocr_provider: str = "claude-code"

    # Claude API settings (needed for "api" or "handwriting-ocr" providers)
    anthropic_api_key: str = ""

    # HandwritingOCR settings (only needed if ocr_provider is "handwriting-ocr")
    handwriting_ocr_api_key: str = ""
    handwriting_ocr_url: str = "https://www.handwritingocr.com/api/v3/documents"

    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000

    # Claude model settings
    claude_model: str = "opus"  # For claude-code CLI
    claude_api_model: str = "claude-sonnet-4-20250514"  # For direct API

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def journal_path(self) -> Path:
        """Full path to journal folder in vault."""
        return self.vault_path / self.journal_folder

    @property
    def attachments_path(self) -> Path:
        """Full path to attachments folder in vault."""
        return self.vault_path / self.attachments_folder


settings = Settings()
