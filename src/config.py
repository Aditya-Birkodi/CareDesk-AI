import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

_DEFAULT_OPENING_GREETING = (
    "Welcome to SDM Multispeciality Hospital. "
    "I'm your AI receptionist. How may I help you today?"
)
_OPENING_GREETING_RE = re.compile(
    r"\[OPENING_GREETING\]\s*(.*?)\s*\[/OPENING_GREETING\]",
    re.DOTALL,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SYSTEM_PROMPT_PATH = PROJECT_ROOT / "configs" / "system_prompt.txt"
DEFAULT_HOSPITAL_FAQ_PATH = PROJECT_ROOT / "configs" / "hospital_faq.json"

load_dotenv(PROJECT_ROOT / ".env")


def _load_faq_section() -> str:
    faq_path = Path(
        os.getenv("HOSPITAL_FAQ_PATH", str(DEFAULT_HOSPITAL_FAQ_PATH))
    )
    if not faq_path.exists():
        return ""
    entries = json.loads(faq_path.read_text(encoding="utf-8"))
    lines = ["Hospital FAQ — answer directly from this when relevant:"]
    for entry in entries:
        lines.append(f"Q: {entry['question']}")
        lines.append(f"A: {entry['answer']}")
    return "\n".join(lines)


def _parse_opening_greeting(prompt_text: str) -> str:
    match = _OPENING_GREETING_RE.search(prompt_text)
    if not match:
        return _DEFAULT_OPENING_GREETING
    return match.group(1).strip()


def _load_system_prompt() -> tuple[str, str]:
    prompt_path = Path(
        os.getenv("SYSTEM_PROMPT_PATH", str(DEFAULT_SYSTEM_PROMPT_PATH))
    )
    if not prompt_path.exists():
        raise FileNotFoundError(f"System prompt file not found: {prompt_path}")
    base = prompt_path.read_text(encoding="utf-8").strip()
    opening_greeting = _parse_opening_greeting(base)
    faq = _load_faq_section()
    if not faq:
        return base, opening_greeting
    return f"{base}\n\n{faq}", opening_greeting


@dataclass(frozen=True)
class Settings:
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

    whisper_model: str = os.getenv("WHISPER_MODEL", "base.en")
    whisper_device: str = os.getenv("WHISPER_DEVICE", "cpu")
    whisper_compute_type: str = os.getenv("WHISPER_COMPUTE_TYPE", "int8")

    # Kokoro-82M (https://huggingface.co/hexgrad/Kokoro-82M)
    kokoro_repo_id: str = os.getenv("KOKORO_REPO_ID", "hexgrad/Kokoro-82M")
    kokoro_model_dir: Path = Path(
        os.getenv("KOKORO_MODEL_DIR", str(PROJECT_ROOT / "models" / "kokoro-82M"))
    )
    kokoro_voice: str = os.getenv("KOKORO_VOICE", "af_heart")
    kokoro_lang: str = os.getenv("KOKORO_LANG", "a")
    kokoro_device: str = os.getenv("KOKORO_DEVICE", "auto")
    kokoro_speed: float = float(os.getenv("KOKORO_SPEED", "1.0"))

    system_prompt_path: Path = Path(
        os.getenv("SYSTEM_PROMPT_PATH", str(DEFAULT_SYSTEM_PROMPT_PATH))
    )
    system_prompt: str = ""
    opening_greeting: str = _DEFAULT_OPENING_GREETING

    def __post_init__(self) -> None:
        prompt, greeting = _load_system_prompt()
        object.__setattr__(self, "system_prompt", prompt)
        object.__setattr__(self, "opening_greeting", greeting)

    sample_rate: int = int(os.getenv("SAMPLE_RATE", "16000"))

    timezone: str = os.getenv("TIMEZONE", "Asia/Kolkata")

    hospital_faq_path: Path = Path(
        os.getenv("HOSPITAL_FAQ_PATH", str(PROJECT_ROOT / "configs" / "hospital_faq.json"))
    )
    catalog_db_path: Path = Path(
        os.getenv("CATALOG_DB_PATH", str(PROJECT_ROOT / "data" / "catalog.db"))
    )
    appointments_db_path: Path = Path(
        os.getenv("APPOINTMENTS_DB_PATH", str(PROJECT_ROOT / "data" / "appointments.db"))
    )

    livekit_url: str = os.getenv("LIVEKIT_URL", "ws://localhost:7880")
    livekit_api_key: str = os.getenv("LIVEKIT_API_KEY", "devkey")
    livekit_api_secret: str = os.getenv("LIVEKIT_API_SECRET", "secret")

    web_host: str = os.getenv("WEB_HOST", "0.0.0.0")
    web_port: int = int(os.getenv("WEB_PORT", "8000"))

    cors_origins: str = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    admin_api_key: str = os.getenv("ADMIN_API_KEY", "")

    jwt_secret: str = os.getenv("JWT_SECRET", os.getenv("ADMIN_API_KEY", "change-me-in-production"))
    jwt_expire_hours: int = int(os.getenv("JWT_EXPIRE_HOURS", "24"))
    admin_email: str = os.getenv("ADMIN_EMAIL", "admin@sdmhospital.com")
    admin_password: str = os.getenv("ADMIN_PASSWORD", "admin123")
    admin_name: str = os.getenv("ADMIN_NAME", "Hospital Admin")

    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
