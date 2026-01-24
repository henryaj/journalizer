"""Journalizer API server."""

import asyncio
import base64
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import settings
from ocr import transcribe_image, TranscriptionResult, JournalEntry
from obsidian import save_journal_entry

app = FastAPI(
    title="Journalizer",
    description="Handwritten journal OCR to Obsidian",
    version="0.1.0",
)

# Allow CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class UploadRequest(BaseModel):
    """Request body for journal upload."""

    images: list[str]  # Base64-encoded images
    date: Optional[str] = None  # ISO date string, if known


class UploadResponse(BaseModel):
    """Response from upload endpoint."""

    success: bool
    transcription: TranscriptionResult
    file_path: str
    needs_date: bool


class SaveRequest(BaseModel):
    """Request to save a journal entry with confirmed date."""

    transcription: TranscriptionResult
    date: str  # ISO date string
    images: list[str]  # Base64-encoded images


class SaveResponse(BaseModel):
    """Response from save endpoint."""

    success: bool
    file_path: str
    message: str


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "ok",
        "vault_path": str(settings.vault_path),
        "vault_exists": settings.vault_path.exists(),
        "ocr_provider": settings.ocr_provider,
    }


@app.post("/api/transcribe", response_model=UploadResponse)
async def transcribe_journal(request: UploadRequest):
    """
    Transcribe handwritten journal images.

    Returns the transcription and whether a date was detected.
    If no date detected, frontend should prompt user for date.
    """
    if not request.images:
        raise HTTPException(status_code=400, detail="No images provided")

    # Save images to temp files for processing
    temp_paths = []
    try:
        for i, img_data in enumerate(request.images):
            # Remove data URL prefix if present
            if "," in img_data:
                img_data = img_data.split(",")[1]

            img_bytes = base64.b64decode(img_data)
            temp_file = tempfile.NamedTemporaryFile(
                suffix=".jpg", delete=False, prefix=f"journal_{i}_"
            )
            temp_file.write(img_bytes)
            temp_file.close()
            temp_paths.append(temp_file.name)

        # Transcribe all images
        result = await transcribe_image(temp_paths)

        # Use the result's needs_date property (checks all entries)
        needs_date = result.needs_date

        # If a date was provided, apply it to entries without dates
        if request.date:
            for entry in result.entries:
                if not entry.date:
                    entry.date = request.date
                    entry.date_detected = True
            needs_date = False

        return UploadResponse(
            success=True,
            transcription=result,
            file_path="",  # Not saved yet
            needs_date=needs_date,
        )

    finally:
        # Clean up temp files
        for path in temp_paths:
            try:
                Path(path).unlink()
            except Exception:
                pass


@app.post("/api/save", response_model=SaveResponse)
async def save_journal(request: SaveRequest):
    """
    Save transcribed journal entries to Obsidian vault.

    Call this after transcription, once dates are confirmed.
    Saves multiple entries if detected.
    """
    try:
        # Decode images once (shared across all entries)
        image_data = []
        for i, img_data in enumerate(request.images):
            if "," in img_data:
                img_data = img_data.split(",")[1]
            img_bytes = base64.b64decode(img_data)
            image_data.append((f"{i:03d}", img_bytes))

        saved_paths = []
        entries = request.transcription.entries

        # If no entries, create one from the old format
        if not entries:
            entries = [JournalEntry(
                text=request.transcription.text,
                date=request.date,
                tags=request.transcription.tags,
            )]

        for entry in entries:
            # Use entry's date or fallback to request date
            date_str = entry.date or request.date
            entry_date = datetime.fromisoformat(date_str).date()

            # Filter images for this specific entry based on image_indices
            if entry.image_indices:
                entry_images = [
                    image_data[i] for i in entry.image_indices
                    if i < len(image_data)
                ]
            else:
                # Fallback: attach all images if no indices specified
                entry_images = image_data

            # Save to Obsidian vault
            file_path = save_journal_entry(
                date=entry_date,
                text=entry.text,
                images=entry_images,
            )
            saved_paths.append(str(file_path))

        if len(saved_paths) == 1:
            message = f"Saved journal entry for {date_str}"
        else:
            message = f"Saved {len(saved_paths)} journal entries"

        return SaveResponse(
            success=True,
            file_path=saved_paths[0],  # Return first path
            message=message,
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save: {e}")


class QuickSaveRequest(BaseModel):
    """Request for one-shot capture and save."""
    images: list[str]  # Base64-encoded images


class QuickSaveResponse(BaseModel):
    """Response from quick save."""
    success: bool
    message: str


async def process_and_save_images(images: list[str]):
    """Background task to transcribe and save images."""
    import sys
    print(f"[Background] Starting processing of {len(images)} image(s)...", flush=True)
    sys.stdout.flush()

    temp_paths = []
    try:
        # Save images to temp files for processing
        for i, img_data in enumerate(images):
            if "," in img_data:
                img_data = img_data.split(",")[1]

            img_bytes = base64.b64decode(img_data)
            temp_file = tempfile.NamedTemporaryFile(
                suffix=".jpg", delete=False, prefix=f"journal_{i}_"
            )
            temp_file.write(img_bytes)
            temp_file.close()
            temp_paths.append(temp_file.name)

        # Transcribe all images
        result = await transcribe_image(temp_paths)

        # Decode images for saving
        image_data = []
        for i, img_data in enumerate(images):
            if "," in img_data:
                img_data = img_data.split(",")[1]
            img_bytes = base64.b64decode(img_data)
            image_data.append((f"{i:03d}", img_bytes))

        # Save each entry
        for entry in result.entries:
            # Use entry's date or today's date
            if entry.date:
                entry_date = datetime.fromisoformat(entry.date).date()
            else:
                entry_date = datetime.now().date()

            # Filter images for this specific entry based on image_indices
            if entry.image_indices:
                entry_images = [
                    image_data[i] for i in entry.image_indices
                    if i < len(image_data)
                ]
            else:
                # Fallback: attach all images if no indices specified
                entry_images = image_data

            save_journal_entry(
                date=entry_date,
                text=entry.text,
                images=entry_images,
            )

        print(f"[Background] Saved {len(result.entries)} journal entries", flush=True)

    except Exception as e:
        import traceback
        print(f"[Background] Failed to process images: {e}", flush=True)
        traceback.print_exc()

    finally:
        for path in temp_paths:
            try:
                Path(path).unlink()
            except Exception:
                pass


@app.post("/api/quick-save", response_model=QuickSaveResponse)
async def quick_save(request: QuickSaveRequest, background_tasks: BackgroundTasks):
    """
    Fire-and-forget: accept images and process in background.

    Returns immediately. Transcription and saving happen async.
    """
    if not request.images:
        raise HTTPException(status_code=400, detail="No images provided")

    # Queue background processing
    background_tasks.add_task(process_and_save_images, request.images)

    return QuickSaveResponse(
        success=True,
        message=f"Processing {len(request.images)} image(s) in background",
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
    )
