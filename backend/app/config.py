import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

APP_NAME = "ANVAYA"
APP_TAGLINE = "Less time on paperwork. More time for people."
APP_VERSION = "1.0.0"

DEFAULT_DB_PATH = BASE_DIR / "data" / "anvaya.db"
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(DEFAULT_DB_PATH)))

_raw_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000,http://localhost:8080,http://127.0.0.1:8080",
)
CORS_ORIGINS = [origin.strip() for origin in _raw_origins.split(",") if origin.strip()]
