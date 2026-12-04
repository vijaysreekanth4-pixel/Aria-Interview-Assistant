"""App settings, read from environment variables / .env."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    # MySQL, e.g. mysql+pymysql://aria:aria_pass@localhost:3306/aria
    DATABASE_URL: str = os.getenv("DATABASE_URL", "mysql+pymysql://aria:aria_pass@localhost:3306/aria")
    # Hosting (e.g. Render) gives a PostgreSQL URL; SQLAlchemy needs the "postgresql://" spelling
    # (and must name the psycopg2 driver explicitly: newer SQLAlchemy defaults to a different one)
    for _p in ("postgres://", "postgresql://"):
        if DATABASE_URL.startswith(_p):
            DATABASE_URL = "postgresql+psycopg2://" + DATABASE_URL[len(_p):]

    # OpenAI (GPT-4o for the interviewer, text-embedding-3-small for RAG)
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

    # Set MOCK_AI=1 to run the whole app without an API key (fake questions and scores)
    MOCK_AI: bool = os.getenv("MOCK_AI", "0") == "1"

    # Auth
    JWT_SECRET: str = os.getenv("JWT_SECRET", "change-me-to-a-long-random-string")
    JWT_HOURS: int = int(os.getenv("JWT_HOURS", "8"))
    COOKIE_SECURE: bool = os.getenv("COOKIE_SECURE", "0") == "1"  # set 1 behind HTTPS

    # HR admin created on first start
    HR_NAME: str = os.getenv("HR_NAME", "HR Admin")
    HR_EMAIL: str = os.getenv("HR_EMAIL", "")
    HR_PASSWORD: str = os.getenv("HR_PASSWORD", "")

    # Where FAISS indexes are stored
    FAISS_DIR: Path = Path(os.getenv("FAISS_DIR", str(BASE_DIR / "data" / "faiss")))
    KNOWLEDGE_FILE: Path = BASE_DIR / "knowledge" / "interview_kb.md"

    # ---- Aria's voice and talking video (all free) ----
    TTS_VOICE: str = os.getenv("TTS_VOICE", "en-IN-NeerjaNeural")      # edge-tts voice; e.g. en-US-JennyNeural, en-GB-SoniaNeural
    TTS_RATE: str = os.getenv("TTS_RATE", "+0%")
    AVATAR_SERVICE_URL: str = os.getenv("AVATAR_SERVICE_URL", "").strip()   # from the Colab notebook; empty = 3D avatar only
    AVATAR_KEY: str = os.getenv("AVATAR_KEY", "")
    AVATAR_PORTRAIT: Path = Path(os.getenv("AVATAR_PORTRAIT", str(BASE_DIR / "assets" / "aria_portrait.png")))
    AVATAR_MAX_WAIT: int = int(os.getenv("AVATAR_MAX_WAIT", "25"))      # seconds the app waits for a video before using the 3D avatar
    AVATAR_TIMEOUT: int = int(os.getenv("AVATAR_TIMEOUT", "240"))
    AVATAR_SIZE_TAG: str = os.getenv("AVATAR_SIZE_TAG", "v1")
    # ---- Anam live avatar (real-time human video, https://lab.anam.ai) ----
    # When ANAM_API_KEY and ANAM_AVATAR_ID are set, Aria appears as a live Anam avatar; our own GPT-4o / LangGraph
    # interviewer still decides every word (Anam's built-in LLM is switched off with CUSTOMER_CLIENT_V1).
    ANAM_API_KEY: str = os.getenv("ANAM_API_KEY", "").strip()
    ANAM_AVATAR_ID: str = os.getenv("ANAM_AVATAR_ID", "0caf57ab-3da9-4d27-b356-53837508aaf6").strip()   # the Anam avatar chosen for Aria
    # Several interviewers: a different one for each interview. Comma-separated "avatarId:Name:voiceId"
    # (Name and voiceId optional), e.g. ANAM_AVATARS=0caf...:Aria,1234...:Rahul:<voice-id>
    ANAM_AVATARS: list[tuple[str, str, str]] = [tuple((x.split(":") + ["", ""])[:3]) for x in os.getenv("ANAM_AVATARS", "").replace(" ", "").split(",") if x]
    ANAM_VOICE_ID: str = os.getenv("ANAM_VOICE_ID", "de23e340-1416-4dd8-977d-065a7ca11697").strip()   # Anam requires a voice; this is their standard female voice
    ANAM_AVATAR_MODEL: str = os.getenv("ANAM_AVATAR_MODEL", "").strip()   # optional, e.g. cara-4.1-express
    ANAM_API_URL: str = os.getenv("ANAM_API_URL", "https://api.anam.ai")
    MEDIA_DIR: Path = Path(os.getenv("MEDIA_DIR", str(BASE_DIR / "data" / "media")))

    CORS_ORIGINS: list[str] = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]


settings = Settings()

if not settings.MOCK_AI and (not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY.lower() in ("none", "-")):
    # No OpenAI key: start in demo mode instead of crashing (add a real key later to switch to GPT-4o)
    print("WARNING: OPENAI_API_KEY is missing, so Aria runs in demo mode (MOCK_AI=1). Add a key to use GPT-4o.")
    settings.MOCK_AI = True
