"""Server-Sent Events for real-time job progress."""

from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse

from backend.database import get_job

router = APIRouter(tags=["sse"])


@router.get("/jobs/{job_id}/stream")
async def stream_job_status(job_id: str):
    """SSE stream that polls database for job status every 2 seconds."""
    job = await get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    async def event_generator():
        while True:
            try:
                job = await get_job(job_id)
                if not job:
                    break

                artifacts = json.loads(job.get("artifacts") or "{}")
                prompt_json = None
                if job.get("prompt_json"):
                    try:
                        prompt_json = json.loads(job["prompt_json"])
                    except (json.JSONDecodeError, TypeError):
                        pass
                if not prompt_json:
                    prompt_json = artifacts.get("prompt_json")

                status = {
                    "current_phase": job.get("current_phase", 0),
                    "phase_status": job.get("status", "pending"),
                    "progress": job.get("progress", 0.0),
                    "current_step": job.get("current_step"),
                    "outfit_name": job.get("outfit_name"),
                    "prompt_json": prompt_json,
                    "artifacts": artifacts,
                    "video_progress": artifacts.get("video_progress", {}),
                    "error": job.get("error"),
                }

                yield {
                    "event": "update",
                    "data": json.dumps(status),
                }

                phase_status = status["phase_status"]
                if phase_status in ("completed", "failed"):
                    break
                if phase_status == "paused":
                    await asyncio.sleep(5)
                else:
                    await asyncio.sleep(2)

            except asyncio.CancelledError:
                break
            except Exception as e:
                yield {
                    "event": "error",
                    "data": json.dumps({"error": str(e)}),
                }
                break

    return EventSourceResponse(event_generator())
