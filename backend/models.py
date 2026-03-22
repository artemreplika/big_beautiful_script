"""Pydantic request/response models for the API."""

from __future__ import annotations

from pydantic import BaseModel


# ---------------------------------------------------------------------------
# Avatars
# ---------------------------------------------------------------------------

class AvatarInfo(BaseModel):
    name: str
    display_name: str
    gender: str
    poses: list[str]
    day_image_url: str
    night_image_url: str


class AvatarListResponse(BaseModel):
    avatars: list[AvatarInfo]


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------

class CreateJobFromTextRequest(BaseModel):
    avatar_name: str
    outfit_description: str
    extraction_mode: str = "outfit_only"  # outfit_only, hair_only, hair_and_outfit


class CreateJobResponse(BaseModel):
    job_id: str
    workflow_id: str | None = None


class JobInfo(BaseModel):
    job_id: str
    avatar_name: str
    generation_type: str
    outfit_name: str | None
    outfit_description: str | None
    current_phase: int
    status: str
    created_at: str
    updated_at: str


class JobListResponse(BaseModel):
    jobs: list[JobInfo]


class PhaseArtifacts(BaseModel):
    """Artifact URLs for each phase."""
    # Phase 1
    extracted_outfit_url: str | None = None
    prompt_json: dict | None = None
    outfit_name: str | None = None
    # Phase 2
    generated_image_url: str | None = None
    # Phase 3
    upscaled_day_url: str | None = None
    upscaled_night_url: str | None = None
    # Phase 4
    animation_urls: dict[str, str] | None = None  # {pose_lighting: url}
    # Phase 5
    final_video_urls: dict[str, str] | None = None
    # Phase 6
    archive_url: str | None = None


class JobStatusResponse(BaseModel):
    job_id: str
    avatar_name: str
    generation_type: str
    outfit_name: str | None
    outfit_description: str | None = None
    current_phase: int
    phase_status: str  # running, paused, completed, failed
    progress: float  # 0.0 - 1.0 within current phase
    current_step: str | None  # human-readable step name
    error: str | None = None
    artifacts: PhaseArtifacts


class ApprovePhaseRequest(BaseModel):
    phase: int


class RerunPhaseRequest(BaseModel):
    phase: int


class UpdatePromptRequest(BaseModel):
    prompt_json: dict
