"""Free voice and talking video for Aria.

Voice: edge-tts (Microsoft Edge's online neural voices, free, no API key).
Video: the SadTalker service in /avatar-service (free on Google Colab), reached via AVATAR_SERVICE_URL.
Files are cached by a hash of the text, so the same sentence is never generated twice.
"""
import asyncio
import os
import hashlib
import io
import threading
import time
import wave
from pathlib import Path

import httpx

from .config import settings

MEDIA = settings.MEDIA_DIR
MEDIA.mkdir(parents=True, exist_ok=True)
_jobs: dict[str, dict] = {}            # media id -> {"status": pending|ready|failed, "error": str, "t": started}
_lock = threading.Lock()
_avatar_health = {"t": 0.0, "ok": False, "info": {}}


def media_id(text: str) -> str:
    return hashlib.sha256(f"voice2|{settings.TTS_VOICE}|{settings.AVATAR_SIZE_TAG}|{text}".encode()).hexdigest()[:32]


def audio_path(mid: str) -> Path:
    return MEDIA / f"{mid}.mp3"


def video_path(mid: str) -> Path:
    return MEDIA / f"{mid}.mp4"


# ---------------- voice ----------------
def _silent_wav(seconds: float) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        w.writeframes(b"\x00\x00" * int(16000 * seconds))
    return buf.getvalue()


def synthesize(text: str) -> tuple[str, bool]:
    """Create (or reuse) the mp3 for this text. Returns (media id, ok)."""
    mid = media_id(text)
    path = audio_path(mid)
    if path.exists() and path.stat().st_size > 0:
        return mid, True
    if os.getenv("SILENT_TTS") == "1":                      # automated tests only: a silent clip of about the right length
        path.write_bytes(_silent_wav(min(20, 0.4 + len(text) * 0.06)))
        return mid, True
    try:
        import edge_tts

        async def run():
            await edge_tts.Communicate(text, settings.TTS_VOICE, rate=settings.TTS_RATE).save(str(path))
        asyncio.run(run())
        return mid, path.exists() and path.stat().st_size > 0
    except Exception as e:                                  # no internet / service change: the browser voice takes over
        print("edge-tts failed:", e)
        path.unlink(missing_ok=True)
        return mid, False


# ---------------- talking video ----------------
def avatar_enabled() -> bool:
    return bool(settings.AVATAR_SERVICE_URL)


def avatar_online() -> bool:
    """Cached health check of the Colab service (every 30 s at most)."""
    if not avatar_enabled():
        return False
    if time.time() - _avatar_health["t"] < 30:
        return _avatar_health["ok"]
    try:
        r = httpx.get(settings.AVATAR_SERVICE_URL.rstrip("/") + "/health", headers={"X-Avatar-Key": settings.AVATAR_KEY}, timeout=6)
        _avatar_health.update(ok=r.status_code == 200, info=r.json() if r.status_code == 200 else {}, t=time.time())
    except Exception:
        _avatar_health.update(ok=False, info={}, t=time.time())
    return _avatar_health["ok"]


def _make_video(mid: str):
    try:
        files = {"audio": ("speech.mp3", audio_path(mid).read_bytes(), "audio/mpeg")}
        if settings.AVATAR_PORTRAIT.exists():
            files["portrait"] = ("portrait.png", settings.AVATAR_PORTRAIT.read_bytes(), "image/png")
        r = httpx.post(settings.AVATAR_SERVICE_URL.rstrip("/") + "/talk", headers={"X-Avatar-Key": settings.AVATAR_KEY},
                       files=files, timeout=settings.AVATAR_TIMEOUT)
        if r.status_code != 200 or not r.headers.get("content-type", "").startswith("video"):
            raise RuntimeError(f"avatar service {r.status_code}: {r.text[:300]}")
        video_path(mid).write_bytes(r.content)
        with _lock:
            _jobs[mid] = {"status": "ready"}
    except Exception as e:
        print("avatar video failed:", e)
        with _lock:
            _jobs[mid] = {"status": "failed", "error": str(e)[:300]}
        _avatar_health["t"] = 0                             # re-check health next time


def request_video(mid: str) -> str:
    """Start making the talking video for an existing audio clip. Returns pending | ready | failed | off."""
    if video_path(mid).exists():
        return "ready"
    if not avatar_enabled() or not audio_path(mid).exists() or not avatar_online():
        return "off"
    with _lock:
        job = _jobs.get(mid)
        if job and job["status"] == "pending":
            return "pending"
        _jobs[mid] = {"status": "pending", "t": time.time()}
    threading.Thread(target=_make_video, args=(mid,), daemon=True).start()
    return "pending"


def video_status(mid: str) -> str:
    if video_path(mid).exists():
        return "ready"
    job = _jobs.get(mid)
    return job["status"] if job else "off"


def cleanup(max_age_hours: float = 24):
    cutoff = time.time() - max_age_hours * 3600
    for f in MEDIA.glob("*"):
        if f.stat().st_mtime < cutoff:
            f.unlink(missing_ok=True)
