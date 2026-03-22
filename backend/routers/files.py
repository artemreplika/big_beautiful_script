"""File serving endpoints for generated assets."""

from __future__ import annotations

import mimetypes
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from backend.config import OUTPUT_DIR

router = APIRouter(tags=["files"])


def _safe_path(job_id: str, *parts: str) -> Path:
    """Resolve a path within the job directory, preventing path traversal."""
    base = OUTPUT_DIR / job_id
    resolved = base.joinpath(*parts).resolve()
    if not str(resolved).startswith(str(base.resolve())):
        raise HTTPException(status_code=403, detail="Path traversal not allowed")
    return resolved


@router.get("/files/{job_id}/{step}/{filename:path}")
async def serve_file(job_id: str, step: str, filename: str):
    """Serve a generated file from a specific step."""
    path = _safe_path(job_id, step, filename)
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    media_type = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    return FileResponse(str(path), media_type=media_type)


@router.get("/files/{job_id}/archive")
async def serve_archive(job_id: str):
    """Serve the final ZIP archive."""
    step13_dir = OUTPUT_DIR / job_id / "step13_sort"
    if not step13_dir.exists():
        raise HTTPException(status_code=404, detail="Archive not ready")

    zips = list(step13_dir.glob("*.zip"))
    if not zips:
        raise HTTPException(status_code=404, detail="No archive found")

    return FileResponse(
        str(zips[0]),
        media_type="application/zip",
        filename=zips[0].name,
    )
