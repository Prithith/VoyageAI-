"""
Centralized configuration loader.

Why this exists (instead of calling os.getenv() everywhere):
- Single source of truth for config -> easier to test and reason about
- Fails fast and loudly if something required is missing, instead of
  a mysterious error three layers deep inside an agent
- Makes swapping the LLM provider later a one-file change
"""

import os
from dotenv import load_dotenv

load_dotenv()  # reads the local .env file into environment variables


class Settings:
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    GEOAPIFY_API_KEY: str = os.getenv("GEOAPIFY_API_KEY", "")

    def validate(self) -> None:
        """Fail fast with a clear message if required config is missing."""
        if not self.GOOGLE_API_KEY or self.GOOGLE_API_KEY == "your_gemini_api_key_here":
            raise ValueError(
                "GOOGLE_API_KEY is not set. Copy .env.example to .env and add "
                "your key from https://aistudio.google.com/apikey"
            )

    def validate_geoapify(self) -> None:
        """Separate check so agents that don't need this API don't require it."""
        if not self.GEOAPIFY_API_KEY or self.GEOAPIFY_API_KEY == "your_geoapify_key_here":
            raise ValueError(
                "GEOAPIFY_API_KEY is not set. Copy .env.example to .env and add "
                "your key from https://myprojects.geoapify.com/"
            )


settings = Settings()
