
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    AI_MODE: Literal["mock", "groq"] = "mock"

    GROQ_API_KEY: str = ""

    GROQ_MODEL: str = ""

    GROQ_API_URL: str = (
        "https://api.groq.com/openai/v1/chat/completions"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
