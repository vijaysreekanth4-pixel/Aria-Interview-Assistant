# Aria talking-video service (free)

`Aria_Avatar_Colab.ipynb` runs this on Google Colab's free GPU and prints the URL + key for `backend/.env`.

`server.py` is the service itself (FastAPI + SadTalker). To run it on your own NVIDIA GPU machine instead:

```bash
git clone https://github.com/OpenTalker/SadTalker && cd SadTalker && bash scripts/download_models.sh
pip install -r requirements.txt fastapi uvicorn python-multipart   # then apply the fixes from notebook step 3
AVATAR_KEY=choose-a-secret SADTALKER_DIR=$PWD AVATAR_WORK=./work uvicorn server:app --port 7860
```

API: `GET /health`, `POST /portrait` (image), `POST /talk` (audio, optional portrait) → `video/mp4`.
Every request needs the header `X-Avatar-Key`.
