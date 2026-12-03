"""Aria's voice and talking video for the interview room."""
import re

import httpx

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .. import speech
from ..auth import current_user
from ..config import settings
from ..models import User

router = APIRouter(prefix="/api/media", tags=["media"])
MID = re.compile(r"^[0-9a-f]{32}$")


class SayIn(BaseModel):
    text: str


@router.get("/config")
def config(_: User = Depends(current_user)):
    return {"voice": True, "video_enabled": speech.avatar_enabled(), "video_online": speech.avatar_online(),
            "max_wait": settings.AVATAR_MAX_WAIT, "portrait": "/api/media/portrait",
            "anam_enabled": bool(settings.ANAM_API_KEY and (settings.ANAM_AVATARS or settings.ANAM_AVATAR_ID))}


def pick_interviewer(interview_id: int | None) -> tuple[str, str, str]:
    """One interviewer per interview: the same interview always gets the same person, the next interview the next person."""
    team = [(a, n or "Aria", v or settings.ANAM_VOICE_ID) for a, n, v in settings.ANAM_AVATARS] \
        or [(settings.ANAM_AVATAR_ID, "Aria", settings.ANAM_VOICE_ID)]
    return team[(interview_id or 0) % len(team)]


class AnamIn(BaseModel):
    interview_id: int | None = None


@router.post("/anam/session")
def anam_session(body: AnamIn | None = None, _: User = Depends(current_user)):
    """Swap the secret Anam API key (server only) for a short-lived session token the browser can use."""
    if not (settings.ANAM_API_KEY and (settings.ANAM_AVATARS or settings.ANAM_AVATAR_ID)):
        raise HTTPException(404, "Anam avatar is not configured.")
    avatar_id, name, voice_id = pick_interviewer(body.interview_id if body else None)
    persona = {"name": name, "avatarId": avatar_id, "llmId": "CUSTOMER_CLIENT_V1"}
    if voice_id:
        persona["voiceId"] = voice_id
    if settings.ANAM_AVATAR_MODEL:
        persona["avatarModel"] = settings.ANAM_AVATAR_MODEL
    try:
        r = httpx.post(f"{settings.ANAM_API_URL}/v1/auth/session-token", json={"personaConfig": persona},
                       headers={"Authorization": f"Bearer {settings.ANAM_API_KEY}"}, timeout=20)
    except httpx.HTTPError as e:
        raise HTTPException(502, f"Could not reach Anam: {e}")
    if r.status_code >= 400:
        raise HTTPException(502, f"Anam refused the session ({r.status_code}): {r.text[:300]}")
    token = r.json().get("sessionToken")
    if not token:
        raise HTTPException(502, "Anam sent no session token.")
    return {"sessionToken": token, "name": name}


@router.post("/say")
def say(body: SayIn, _: User = Depends(current_user)):
    text = " ".join(body.text.split())[:700]
    if not text:
        raise HTTPException(400, "Nothing to say.")
    mid, ok = speech.synthesize(text)
    return {"id": mid, "audio": f"/api/media/audio/{mid}" if ok else None,
            "video": speech.request_video(mid) if ok else "off"}


@router.get("/audio/{mid}")
def audio(mid: str, _: User = Depends(current_user)):
    if not MID.match(mid) or not speech.audio_path(mid).exists():
        raise HTTPException(404, "Not found")
    p = speech.audio_path(mid)
    return FileResponse(p, media_type="audio/wav" if p.read_bytes()[:4] == b"RIFF" else "audio/mpeg")


@router.get("/video/{mid}")
def video(mid: str, _: User = Depends(current_user)):
    if not MID.match(mid):
        raise HTTPException(404, "Not found")
    st = speech.video_status(mid)
    return {"status": st, "url": f"/api/media/video/{mid}/file" if st == "ready" else None}


@router.get("/video/{mid}/file")
def video_file(mid: str, _: User = Depends(current_user)):
    if not MID.match(mid) or not speech.video_path(mid).exists():
        raise HTTPException(404, "Not found")
    return FileResponse(speech.video_path(mid), media_type="video/mp4")


@router.get("/portrait")
def portrait(_: User = Depends(current_user)):
    if not settings.AVATAR_PORTRAIT.exists():
        raise HTTPException(404, "No portrait")
    return FileResponse(settings.AVATAR_PORTRAIT)
