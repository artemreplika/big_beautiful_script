"""Avatar listing and image serving endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from backend.config import AVATAR_REGISTRY, AVATARS_DIR, get_available_poses
from backend.models import AvatarInfo, AvatarListResponse

router = APIRouter(tags=["avatars"])


@router.get("/avatars", response_model=AvatarListResponse)
async def list_avatars():
    avatars = []
    for name, info in AVATAR_REGISTRY.items():
        day_path = AVATARS_DIR / f"{name}_day.png"
        night_path = AVATARS_DIR / f"{name}_night.png"
        if day_path.exists():
            avatars.append(AvatarInfo(
                name=name,
                display_name=info["display_name"],
                gender=info["gender"],
                poses=get_available_poses(name),
                day_image_url=f"/api/avatars/{name}/day",
                night_image_url=f"/api/avatars/{name}/night",
            ))
    return AvatarListResponse(avatars=avatars)


@router.get("/avatars/{name}/{lighting}")
async def get_avatar_image(name: str, lighting: str):
    if name not in AVATAR_REGISTRY:
        raise HTTPException(status_code=404, detail="Avatar not found")
    if lighting not in ("day", "night"):
        raise HTTPException(status_code=400, detail="Invalid lighting")

    path = AVATARS_DIR / f"{name}_{lighting}.png"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(str(path), media_type="image/png")
