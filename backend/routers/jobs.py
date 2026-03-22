"""Job CRUD, pipeline start, approval, and rerun endpoints."""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from backend.config import get_step_dir
from backend.database import create_job, get_job, update_job, list_jobs
from backend.models import (
    CreateJobFromTextRequest, CreateJobResponse,
    JobInfo, JobListResponse, JobStatusResponse,
    ApprovePhaseRequest, RerunPhaseRequest, UpdatePromptRequest,
    PhaseArtifacts,
)
from backend.pipeline_runner import runner

router = APIRouter(tags=["jobs"])


@router.post("/jobs/from-text", response_model=CreateJobResponse)
async def create_job_from_text(request: CreateJobFromTextRequest):
    """Create a job from text description and start the pipeline."""
    job_id = uuid.uuid4().hex[:12]

    await create_job(
        job_id=job_id,
        avatar_name=request.avatar_name,
        generation_type="from_text",
        outfit_description=request.outfit_description,
        extraction_mode=request.extraction_mode,
    )

    await runner.start_phase(job_id, phase=1)
    return CreateJobResponse(job_id=job_id)


@router.post("/jobs/from-ref", response_model=CreateJobResponse)
async def create_job_from_ref(
    avatar_name: str = Form(...),
    file: UploadFile = File(...),
    extraction_mode: str = Form("outfit_only"),
    include_accessories: bool = Form(False),
):
    """Create a job from uploaded reference image."""
    job_id = uuid.uuid4().hex[:12]

    # Save uploaded file
    step_dir = get_step_dir(job_id, "upload")
    ref_path = step_dir / file.filename
    ref_path.parent.mkdir(parents=True, exist_ok=True)
    with open(ref_path, "wb") as f:
        content = await file.read()
        f.write(content)

    await create_job(
        job_id=job_id,
        avatar_name=avatar_name,
        generation_type="from_ref",
        reference_image_path=str(ref_path),
        extraction_mode=extraction_mode,
        include_accessories=include_accessories,
    )

    await runner.start_phase(job_id, phase=1)
    return CreateJobResponse(job_id=job_id)


@router.get("/jobs", response_model=JobListResponse)
async def get_jobs():
    """List all jobs (memory feature)."""
    rows = await list_jobs()
    jobs = [
        JobInfo(
            job_id=r["id"],
            avatar_name=r["avatar_name"],
            generation_type=r["generation_type"],
            outfit_name=r.get("outfit_name"),
            outfit_description=r.get("outfit_description"),
            current_phase=r.get("current_phase", 0),
            status=r.get("status", "created"),
            created_at=r["created_at"],
            updated_at=r["updated_at"],
        )
        for r in rows
    ]
    return JobListResponse(jobs=jobs)


@router.get("/jobs/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """Get job status from database."""
    job = await get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    artifacts_raw = json.loads(job.get("artifacts") or "{}")
    prompt_json = json.loads(job["prompt_json"]) if job.get("prompt_json") else artifacts_raw.get("prompt_json")

    return JobStatusResponse(
        job_id=job_id,
        avatar_name=job["avatar_name"],
        generation_type=job["generation_type"],
        outfit_name=job.get("outfit_name"),
        outfit_description=job.get("outfit_description"),
        current_phase=job.get("current_phase", 0),
        phase_status=job.get("status", "pending"),
        progress=job.get("progress", 0.0),
        current_step=job.get("current_step"),
        error=job.get("error"),
        artifacts=PhaseArtifacts(
            extracted_outfit_url=artifacts_raw.get("extracted_outfit_url"),
            prompt_json=prompt_json,
            outfit_name=job.get("outfit_name") or artifacts_raw.get("outfit_name"),
            generated_image_url=artifacts_raw.get("generated_image_url"),
            upscaled_day_url=artifacts_raw.get("upscaled_day_url"),
            upscaled_night_url=artifacts_raw.get("upscaled_night_url"),
            animation_urls=artifacts_raw.get("animation_urls"),
            final_video_urls=artifacts_raw.get("final_video_urls"),
            archive_url=artifacts_raw.get("archive_url"),
        ),
    )


@router.post("/jobs/{job_id}/approve")
async def approve_phase(job_id: str, request: ApprovePhaseRequest):
    """Approve current phase and continue to next."""
    job = await get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    status = job.get("status")
    if status != "paused":
        raise HTTPException(status_code=400, detail=f"Job is not paused (status: {status})")

    next_phase = (job.get("current_phase", 0)) + 1
    await runner.start_phase(job_id, phase=next_phase)
    return {"status": "approved", "phase": next_phase}


@router.post("/jobs/{job_id}/rerun")
async def rerun_phase(job_id: str, request: RerunPhaseRequest):
    """Re-run a specific phase."""
    job = await get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    await runner.start_phase(job_id, phase=request.phase)
    return {"status": "rerun_requested", "phase": request.phase}


@router.put("/jobs/{job_id}/prompt")
async def update_prompt(job_id: str, request: UpdatePromptRequest):
    """Update the prompt JSON for a job."""
    job = await get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    await update_job(job_id, prompt_json=json.dumps(request.prompt_json))
    return {"status": "prompt_updated"}
