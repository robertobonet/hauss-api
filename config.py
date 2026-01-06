# config.py
import os
from functools import lru_cache

class Settings:
    EASYBROKER_API_KEY: str = os.getenv("EASYBROKER_API_KEY", "")
    EASYBROKER_BASE_URL: str = "https://api.easybroker.com/v1"
    COUNTRY_CODE: str = "MX"

    DEFAULT_LIMIT: int = 10
    MAX_LIMIT: int = 50


@lru_cache
def get_settings() -> Settings:
    return Settings()


