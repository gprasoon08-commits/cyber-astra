import os
from pathlib import Path

from dotenv import dotenv_values
from pydantic import BaseModel, SecretStr


class Settings(BaseModel):
    database_path: Path = Path("data/cyber_astra.db")
    api_key: SecretStr
    model: str
    live_model: str
    vt_key: SecretStr = SecretStr("")
    browsing_key: SecretStr = SecretStr("")

    @property
    def missing(self) -> list[str]:
        fields = {"GEMINI_API_KEY": self.api_key.get_secret_value(), "GEMINI_MODEL": self.model}
        return [name for name, value in fields.items() if not value]


def load_settings() -> Settings:
    local = dotenv_values(Path(__file__).resolve().parents[1] / ".env", interpolate=False, encoding="utf-8-sig")

    def read(name: str) -> str:
        return (os.getenv(name, local.get(name)) or "").strip()

    return Settings(api_key=SecretStr(read("GEMINI_API_KEY")), model=read("GEMINI_MODEL"),
                    database_path=Path(__file__).resolve().parents[1] / (read("DATABASE_PATH") or "data/cyber_astra.db"),
                    vt_key=SecretStr(read("VIRUSTOTAL_API_KEY")),
                    browsing_key=SecretStr(read("GOOGLE_SAFE_BROWSING_API_KEY")),
                    live_model=read("GEMINI_LIVE_MODEL"))
