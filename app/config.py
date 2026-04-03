from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    # Anthropic
    anthropic_api_key: str

    # SMTP
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str
    smtp_password: str
    smtp_from: str

    # App
    otp_expiry_seconds: int = 300
    conversation_history_pairs: int = 5
    top_k_results: int = 5

    # Paths
    documents_dir: Path = BASE_DIR / "documents"
    chroma_db_dir: Path = BASE_DIR / "chroma_db"

    # Claude model
    claude_model: str = "claude-sonnet-4-6"


settings = Settings()
