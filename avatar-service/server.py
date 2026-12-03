"""Aria talking-video service (free, open source).

Turns ONE portrait photo + a speech audio file into a talking-head MP4 using SadTalker
(https://github.com/OpenTalker/SadTalker, Apache-2.0). Needs a GPU: run it free on Google Colab
with the notebook in this folder, or on any machine with an NVIDIA GPU.

Endpoints
  GET  /health                -> {"ok": true, "gpu": "...", "portrait": true}
  POST /portrait   (file)     -> set the default portrait (PNG/JPG, one clear front-facing face)
  POST /talk       (audio, [portrait]) -> video/mp4

Security: every request must send header  X-Avatar-Key: <AVATAR_KEY>  (set in the notebook).
"""
import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse

SADTALKER_DIR = Path(os.getenv("SADTALKER_DIR", "/content/SadTalker"))
WORK = Path(os.getenv("AVATAR_WORK", "/content/avatar_work"))
AVATAR_KEY = os.getenv("AVATAR_KEY", "")
SIZE = os.getenv("AVATAR_SIZE", "256")            # 256 = fast, 512 = sharper but ~3x slower
ENHANCER = os.getenv("AVATAR_ENHANCER", "")       # "" (fast) or "gfpgan" (better face, slower)
PREPROCESS = os.getenv("AVATAR_PREPROCESS", "crop")  # crop = face only (fast); full = whole photo
STILL = os.getenv("AVATAR_STILL", "1") == "1"     # 1 = calm head, like a professional interviewer

WORK.mkdir(parents=True, exist_ok=True)
PORTRAIT = WORK / "portrait.png"
_gpu_lock = threading.Lock()                       # one video at a time on a small free GPU

app = FastAPI(title="Aria avatar video service")


def _check(key: str | None):
    if AVATAR_KEY and key != AVATAR_KEY:
        raise HTTPException(401, "Wrong or missing X-Avatar-Key")


def _gpu_name() -> str:
    try:
        import torch
        return torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none (CPU, very slow)"
    except Exception:
        return "unknown"


@app.get("/health")
def health(x_avatar_key: str | None = Header(None)):
    _check(x_avatar_key)
    return {"ok": True, "gpu": _gpu_name(), "portrait": PORTRAIT.exists(), "size": SIZE}


@app.post("/portrait")
async def set_portrait(file: UploadFile = File(...), x_avatar_key: str | None = Header(None)):
    _check(x_avatar_key)
    data = await file.read()
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(400, "Portrait is larger than 8 MB")
    PORTRAIT.write_bytes(data)
    return {"ok": True}


@app.post("/talk")
async def talk(audio: UploadFile = File(...), portrait: UploadFile | None = File(None), x_avatar_key: str | None = Header(None)):
    _check(x_avatar_key)
    for old in WORK.glob("talk_*.mp4"):                      # keep the disk small on Colab
        if time.time() - old.stat().st_mtime > 1800:
            old.unlink(missing_ok=True)
    job = Path(tempfile.mkdtemp(dir=WORK))
    try:
        audio_path = job / ("speech" + (Path(audio.filename or "a.mp3").suffix or ".mp3"))
        audio_path.write_bytes(await audio.read())
        if portrait is not None and portrait.filename:
            img = job / "portrait.png"
            img.write_bytes(await portrait.read())
        elif PORTRAIT.exists():
            img = PORTRAIT
        else:
            raise HTTPException(400, "No portrait set. POST /portrait first, or send one with the request.")

        # SadTalker wants WAV; convert anything else with ffmpeg
        wav = job / "speech.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(audio_path), "-ar", "16000", "-ac", "1", str(wav)], check=True)

        out_dir = job / "out"
        cmd = ["python", "inference.py", "--driven_audio", str(wav), "--source_image", str(img),
               "--result_dir", str(out_dir), "--preprocess", PREPROCESS, "--size", SIZE, "--batch_size", "4"]
        if STILL:
            cmd.append("--still")
        if ENHANCER:
            cmd += ["--enhancer", ENHANCER]
        t0 = time.time()
        with _gpu_lock:
            r = subprocess.run(cmd, cwd=SADTALKER_DIR, capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            raise HTTPException(500, "SadTalker failed: " + (r.stderr or r.stdout)[-800:])
        videos = sorted(out_dir.rglob("*.mp4"), key=lambda p: p.stat().st_mtime)
        if not videos:
            raise HTTPException(500, "SadTalker produced no video")
        final = WORK / f"talk_{int(time.time() * 1000)}.mp4"
        # web-friendly H.264 + AAC so every browser can play it
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(videos[-1]), "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(final)], check=True)
        print(f"video ready in {time.time() - t0:.1f}s -> {final.name}")
        return FileResponse(final, media_type="video/mp4", filename="aria.mp4")
    except subprocess.TimeoutExpired:
        raise HTTPException(504, "Video generation took too long")
    finally:
        shutil.rmtree(job, ignore_errors=True)


@app.exception_handler(Exception)
async def unhandled(_, exc: Exception):
    return JSONResponse({"detail": f"{type(exc).__name__}: {exc}"}, status_code=500)
