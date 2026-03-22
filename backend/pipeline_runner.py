"""In-process async pipeline runner — replaces Temporal workflow orchestration.

Runs pipeline phases as background asyncio tasks, persists state to SQLite.
All service functions are synchronous and run via asyncio.to_thread().
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from pathlib import Path

from backend.config import (
    AVATARS_DIR, LIGHTINGS, ALL_POSES,
    FAL_CONCURRENCY_LIMIT, get_step_dir, get_job_dir,
)
from backend.database import get_job, update_job

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Filename helper (ported from temporal/activities.py)
# ---------------------------------------------------------------------------


def _name(avatar: str, outfit: str, lighting: str = "", pose: str = "", ext: str = "png") -> str:
    """Build output filename: {avatar}_{outfit}[_{lighting}][_{pose}].{ext}"""
    parts = [avatar, outfit]
    if lighting:
        parts.append(lighting)
    if pose:
        parts.append(pose)
    return "_".join(parts) + f".{ext}"


# ---------------------------------------------------------------------------
# Retry wrapper for fal.ai calls
# ---------------------------------------------------------------------------

_MAX_RETRIES = 5
_RETRY_BASE_DELAY = 10


async def _retry(fn, *args, retries: int = _MAX_RETRIES, **kwargs):
    """Run a sync function in a thread with retry logic."""
    last_err = None
    for attempt in range(retries):
        try:
            return await asyncio.to_thread(fn, *args, **kwargs)
        except Exception as e:
            last_err = e
            delay = min(_RETRY_BASE_DELAY * (2 ** attempt), 120)
            logger.warning(f"Attempt {attempt + 1}/{retries} failed: {e}. Retrying in {delay}s...")
            await asyncio.sleep(delay)
    raise last_err  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Pipeline Runner
# ---------------------------------------------------------------------------


class PipelineRunner:
    """Manages async execution of pipeline phases for avatar customization jobs."""

    def __init__(self) -> None:
        self._running_tasks: dict[str, asyncio.Task] = {}
        self._semaphore: asyncio.Semaphore | None = None

    @property
    def semaphore(self) -> asyncio.Semaphore:
        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(FAL_CONCURRENCY_LIMIT)
        return self._semaphore

    async def start_phase(self, job_id: str, phase: int) -> None:
        """Launch a phase as a background task."""
        # Cancel any existing task for this job
        existing = self._running_tasks.get(job_id)
        if existing and not existing.done():
            existing.cancel()

        task = asyncio.create_task(self._execute_phase(job_id, phase))
        self._running_tasks[job_id] = task
        task.add_done_callback(lambda t: self._running_tasks.pop(job_id, None))

    async def _execute_phase(self, job_id: str, phase: int) -> None:
        """Execute a single phase, updating DB throughout."""
        try:
            await update_job(job_id, current_phase=phase, status="running", progress=0.0, error=None)

            if phase == 1:
                await self._run_phase_1(job_id)
            elif phase == 2:
                await self._run_phase_2(job_id)
            elif phase == 3:
                await self._run_phase_3(job_id)
            elif phase == 4:
                await self._run_phase_4(job_id)
            elif phase == 5:
                await self._run_phase_5(job_id)
            elif phase == 6:
                await self._run_phase_6(job_id)
            else:
                raise ValueError(f"Unknown phase: {phase}")

            final_status = "completed" if phase == 6 else "paused"
            await update_job(job_id, status=final_status, progress=1.0)

        except asyncio.CancelledError:
            logger.info(f"Job {job_id} phase {phase} cancelled")
            await update_job(job_id, status="failed", error="Cancelled")
        except Exception as e:
            logger.exception(f"Job {job_id} phase {phase} failed: {e}")
            await update_job(job_id, status="failed", error=str(e))

    # --- Artifact helpers ---

    async def _get_artifacts(self, job_id: str) -> dict:
        job = await get_job(job_id)
        return json.loads(job.get("artifacts") or "{}") if job else {}

    async def _save_artifacts(self, job_id: str, artifacts: dict) -> None:
        await update_job(job_id, artifacts=json.dumps(artifacts))

    # --- Throttled fal.ai call ---

    async def _fal_call(self, fn, *args, **kwargs):
        """Run a fal.ai service call through the concurrency semaphore with retries."""
        async with self.semaphore:
            return await _retry(fn, *args, **kwargs)

    # --- Phase Implementations ---
    # Ported from backend/temporal/workflows/avatar_workflow.py

    async def _run_phase_1(self, job_id: str) -> None:
        """Phase 1: Outfit extraction (if from_ref) + prompt generation."""
        job = await get_job(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        artifacts = await self._get_artifacts(job_id)
        generation_type = job["generation_type"]
        outfit_description = job.get("outfit_description")
        reference_image_path = job.get("reference_image_path")
        extraction_mode = job.get("extraction_mode") or "outfit_only"
        include_accessories = bool(job.get("include_accessories"))
        extracted_outfit_path = None

        # Step 0: Extract outfit (if from_ref and mode is not hair_only)
        if generation_type == "from_ref" and reference_image_path and extraction_mode != "hair_only":
            await update_job(job_id, current_step="Extracting outfit...", progress=0.2)
            from backend.services.step0_extraction import extract_outfit

            step_dir = get_step_dir(job_id, "step0_outfit_extraction")
            output = step_dir / "extracted_outfit.png"
            await self._fal_call(extract_outfit, reference_image_path, output, include_accessories)
            extracted_outfit_path = str(output)
            artifacts["extracted_outfit_url"] = f"/api/files/{job_id}/step0_outfit_extraction/extracted_outfit.png"
            artifacts["extracted_outfit_path"] = extracted_outfit_path
            await self._save_artifacts(job_id, artifacts)
            await update_job(job_id, progress=0.5)

        # Step 1: Generate prompt
        await update_job(job_id, current_step="Generating prompt...")

        if generation_type == "from_text":
            from backend.services.step1_prompt_generation import generate_prompt_from_text
            prompt_json, outfit_name = await _retry(
                generate_prompt_from_text, outfit_description or "", extraction_mode, retries=3,
            )
        else:
            from backend.services.step1_prompt_generation import generate_prompt_from_ref
            prompt_json, outfit_name = await _retry(
                generate_prompt_from_ref, reference_image_path or "", extracted_outfit_path, extraction_mode, retries=3,
            )

        artifacts["prompt_json"] = prompt_json
        artifacts["outfit_name"] = outfit_name
        await self._save_artifacts(job_id, artifacts)
        await update_job(
            job_id,
            prompt_json=json.dumps(prompt_json),
            outfit_name=outfit_name,
            current_step="Prompt ready",
            progress=1.0,
        )

    async def _run_phase_2(self, job_id: str) -> None:
        """Phase 2: Image generation."""
        job = await get_job(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        artifacts = await self._get_artifacts(job_id)
        avatar_name = job["avatar_name"]
        prompt_json = json.loads(job["prompt_json"]) if job.get("prompt_json") else artifacts.get("prompt_json", {})
        outfit_name = job.get("outfit_name") or artifacts.get("outfit_name", "outfit")
        extracted_outfit_path = artifacts.get("extracted_outfit_path")

        await update_job(job_id, current_step="Generating avatar image...", progress=0.1)

        from backend.services.step2_image_generation import generate_avatar_image

        step_dir = get_step_dir(job_id, "step2_image_generation")
        avatar_day = AVATARS_DIR / f"{avatar_name}_day.png"
        output = step_dir / _name(avatar_name, outfit_name, "day")

        await self._fal_call(
            generate_avatar_image, avatar_day, prompt_json, output, extracted_outfit_path,
        )

        fname = output.name
        artifacts["day_image_path"] = str(output)
        artifacts["generated_image_url"] = f"/api/files/{job_id}/step2_image_generation/{fname}"
        await self._save_artifacts(job_id, artifacts)
        await update_job(job_id, current_step="Image generated", progress=1.0)

    async def _run_phase_3(self, job_id: str) -> None:
        """Phase 3: Nightify + BG composite + Image upscale."""
        job = await get_job(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        artifacts = await self._get_artifacts(job_id)
        avatar_name = job["avatar_name"]
        outfit_name = job.get("outfit_name") or "outfit"
        day_path = artifacts["day_image_path"]

        # Step 3: Nightify
        await update_job(job_id, current_step="Creating night version...", progress=0.1)
        from backend.services.step3_nightification import nightify_image

        step3_dir = get_step_dir(job_id, "step3_nightification")
        night_filename = Path(day_path).name.replace("_day", "_night")
        night_output = step3_dir / night_filename

        await self._fal_call(nightify_image, day_path, night_output)
        night_path = str(night_output)
        artifacts["night_image_path"] = night_path
        await self._save_artifacts(job_id, artifacts)
        await update_job(job_id, progress=0.3)

        # Step 4: BG composite (day + night in parallel)
        await update_job(job_id, current_step="Compositing backgrounds...")
        from backend.services.step4_bg_composite import process_bg_composite

        step4_dir = get_step_dir(job_id, "step4_bg_composite")
        day_fname = Path(day_path).name
        night_fname = Path(night_path).name

        day_no_bg_out = step4_dir / "no_bg" / "day" / day_fname
        day_comp_out = step4_dir / "day" / day_fname
        night_no_bg_out = step4_dir / "no_bg" / "night" / night_fname
        night_comp_out = step4_dir / "night" / night_fname

        day_comp_result, night_comp_result = await asyncio.gather(
            self._fal_call(process_bg_composite, day_path, "day", day_no_bg_out, day_comp_out),
            self._fal_call(process_bg_composite, night_path, "night", night_no_bg_out, night_comp_out),
        )

        artifacts["day_composite_path"] = str(day_comp_result[1])
        artifacts["night_composite_path"] = str(night_comp_result[1])
        artifacts["day_no_bg_path"] = str(day_comp_result[0])
        await self._save_artifacts(job_id, artifacts)
        await update_job(job_id, progress=0.6)

        # Step 5: Image upscale (day + night in parallel)
        await update_job(job_id, current_step="Upscaling images...")
        from backend.services.step5_image_upscale import upscale_image

        step5_dir = get_step_dir(job_id, "step5_image_upscale")
        day_up_out = step5_dir / "day" / Path(artifacts["day_composite_path"]).name
        night_up_out = step5_dir / "night" / Path(artifacts["night_composite_path"]).name
        day_up_out.parent.mkdir(parents=True, exist_ok=True)
        night_up_out.parent.mkdir(parents=True, exist_ok=True)

        await asyncio.gather(
            self._fal_call(upscale_image, artifacts["day_composite_path"], day_up_out),
            self._fal_call(upscale_image, artifacts["night_composite_path"], night_up_out),
        )

        artifacts["upscaled_day_path"] = str(day_up_out)
        artifacts["upscaled_night_path"] = str(night_up_out)
        artifacts["upscaled_day_url"] = f"/api/files/{job_id}/step5_image_upscale/day/{day_up_out.name}"
        artifacts["upscaled_night_url"] = f"/api/files/{job_id}/step5_image_upscale/night/{night_up_out.name}"
        await self._save_artifacts(job_id, artifacts)
        await update_job(job_id, current_step="Images upscaled", progress=1.0)

    async def _run_phase_4(self, job_id: str) -> None:
        """Phase 4: Video generation (8 videos) + Loop (8 loops)."""
        job = await get_job(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        artifacts = await self._get_artifacts(job_id)
        avatar_name = job["avatar_name"]
        outfit_name = job.get("outfit_name") or "outfit"

        upscaled_images = {
            "day": artifacts["upscaled_day_path"],
            "night": artifacts["upscaled_night_path"],
        }

        # Step 6: Video generation
        await update_job(job_id, current_step="Generating videos...", progress=0.0)
        from backend.services.step6_video_generation import generate_video

        step6_dir = get_step_dir(job_id, "step6_video_generation")

        async def _gen_one(lighting: str, pose: str):
            output = step6_dir / _name(avatar_name, outfit_name, lighting, pose, "mp4")
            await self._fal_call(
                generate_video, avatar_name, upscaled_images[lighting], lighting, pose, output,
            )
            return lighting, pose, str(output)

        gen_tasks = [_gen_one(l, p) for l in LIGHTINGS for p in ALL_POSES]
        gen_results = await asyncio.gather(*gen_tasks)

        generated_videos = {}
        for lighting, pose, path in gen_results:
            generated_videos[(lighting, pose)] = path

        await update_job(job_id, progress=0.5)

        # Step 7: Loop
        await update_job(job_id, current_step="Creating seamless loops...")
        from backend.services.step7_loop import loop_video

        step7_dir = get_step_dir(job_id, "step7_loop")

        async def _loop_one(lighting: str, pose: str):
            video_path = generated_videos[(lighting, pose)]
            default_path = generated_videos.get((lighting, "default"), "")
            output = step7_dir / Path(video_path).name
            await self._fal_call(loop_video, video_path, default_path, pose, output)
            return lighting, pose, str(output)

        loop_tasks = [_loop_one(l, p) for l in LIGHTINGS for p in ALL_POSES]
        loop_results = await asyncio.gather(*loop_tasks)

        animation_urls = {}
        looped_videos = {}
        for lighting, pose, path in loop_results:
            key = f"{lighting}_{pose}"
            fname = Path(path).name
            animation_urls[key] = f"/api/files/{job_id}/step7_loop/{fname}"
            looped_videos[key] = path

        artifacts["animation_urls"] = animation_urls
        artifacts["looped_videos"] = looped_videos
        await self._save_artifacts(job_id, artifacts)
        await update_job(job_id, current_step="Animations ready", progress=1.0)

    async def _run_phase_5(self, job_id: str) -> None:
        """Phase 5: Video upscale + composite + default frame + compress."""
        job = await get_job(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        artifacts = await self._get_artifacts(job_id)
        outfit_name = job.get("outfit_name") or "outfit"
        looped = artifacts.get("looped_videos", {})

        # Step 8: Video upscale
        await update_job(job_id, current_step="Upscaling videos...", progress=0.0)
        from backend.services.step8_video_upscale import upscale_video

        step8_dir = get_step_dir(job_id, "step8_video_upscale")

        async def _upscale_one(key: str, path: str):
            parts = key.split("_", 1)
            lighting, pose = parts[0], parts[1]
            output = step8_dir / Path(path).name
            await self._fal_call(upscale_video, path, output)
            return lighting, pose, str(output)

        up_tasks = [_upscale_one(k, v) for k, v in looped.items()]
        up_results = await asyncio.gather(*up_tasks)
        upscaled_vids = {(l, p): path for l, p, path in up_results}
        await update_job(job_id, progress=0.25)

        # Step 9: Composite
        await update_job(job_id, current_step="Compositing videos...")
        from backend.services.step9_composite import composite_video

        step9_dir = get_step_dir(job_id, "step9_composite")

        async def _comp_one(lighting: str, pose: str, path: str):
            output = step9_dir / Path(path).name
            await asyncio.to_thread(composite_video, path, lighting, output)
            return lighting, pose, str(output)

        comp_tasks = [_comp_one(l, p, path) for (l, p), path in upscaled_vids.items()]
        comp_results = await asyncio.gather(*comp_tasks)
        composited_vids = {(l, p): path for l, p, path in comp_results}
        await update_job(job_id, progress=0.5)

        # Step 10: Extract default frames
        await update_job(job_id, current_step="Extracting preview frames...")
        from backend.services.step10_default_frame import extract_default_frame

        step10_dir = get_step_dir(job_id, "step10_default_frame")

        frame_tasks = []
        for (lighting, pose), path in composited_vids.items():
            if pose == "default":
                frame_out = step10_dir / (Path(path).stem + ".png")
                frame_tasks.append(asyncio.to_thread(extract_default_frame, path, frame_out))
        if frame_tasks:
            await asyncio.gather(*frame_tasks)
        await update_job(job_id, progress=0.6)

        # Step 11: Compress
        await update_job(job_id, current_step="Compressing videos...")
        from backend.services.step11_compress import compress_video

        step11_dir = get_step_dir(job_id, "step11_compress")

        async def _compress_one(lighting: str, pose: str, path: str):
            stem = Path(path).stem
            output = step11_dir / f"{stem}.mp4"
            output_2160 = step11_dir / f"{stem}_2160.mp4"
            await asyncio.to_thread(compress_video, path, output, output_2160)
            return lighting, pose, str(output)

        compress_tasks = [_compress_one(l, p, path) for (l, p), path in composited_vids.items()]
        compress_results = await asyncio.gather(*compress_tasks)

        final_video_urls = {}
        for lighting, pose, path in compress_results:
            key = f"{lighting}_{pose}"
            fname = Path(path).name
            final_video_urls[key] = f"/api/files/{job_id}/step11_compress/{fname}"

        artifacts["final_video_urls"] = final_video_urls
        await self._save_artifacts(job_id, artifacts)
        await update_job(job_id, current_step="Videos compressed", progress=1.0)

    async def _run_phase_6(self, job_id: str) -> None:
        """Phase 6: Portrait crop + sort/archive."""
        job = await get_job(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        artifacts = await self._get_artifacts(job_id)
        avatar_name = job["avatar_name"]
        outfit_name = job.get("outfit_name") or "custom"

        # Step 12: Portrait crop
        await update_job(job_id, current_step="Creating portrait...", progress=0.0)
        day_no_bg = artifacts.get("day_no_bg_path")
        if day_no_bg:
            from backend.services.step12_portrait_crop import crop_portrait

            step12_dir = get_step_dir(job_id, "step12_portrait_crop")
            stem = Path(day_no_bg).stem
            portrait = step12_dir / f"{stem}_portrait.png"
            portrait_bg = step12_dir / f"{stem}_portrait_bg.png"
            await asyncio.to_thread(crop_portrait, day_no_bg, portrait, portrait_bg)

        await update_job(job_id, progress=0.5)

        # Step 13: Sort and archive
        await update_job(job_id, current_step="Creating archive...")
        from backend.services.step13_sort import sort_and_archive

        job_dir = get_job_dir(job_id)
        final_dir = get_step_dir(job_id, "step13_sort")
        archive = await asyncio.to_thread(
            sort_and_archive, job_id, avatar_name, outfit_name, job_dir, final_dir,
        )

        artifacts["archive_path"] = str(archive)
        fname = Path(str(archive)).name
        artifacts["archive_url"] = f"/api/files/{job_id}/step13_sort/{fname}"
        await self._save_artifacts(job_id, artifacts)
        await update_job(job_id, current_step="Archive ready", progress=1.0)


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

runner = PipelineRunner()
