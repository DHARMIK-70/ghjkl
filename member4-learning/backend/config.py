"""Configuration settings for the SmartMoney Member 4 Learning Service."""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    service_name: str = "member4-learning"
    service_port: int = 8003
    api_prefix: str = "/api/v1/learning"

    database_url: str = "sqlite:///./member4_learning_dev.db"

    core_api_base: str = "http://localhost:8000/api/v1/core"
    ai_api_base: str = "http://localhost:8001/api/v1/ai"
    market_api_base: str = "http://localhost:8002/api/v1/market"
    learning_api_base: str = "http://localhost:8003/api/v1/learning"

    allowed_origins: str = (
        "http://localhost:8000,http://127.0.0.1:8000,"
        "http://localhost:8003,http://127.0.0.1:8003,"
        "http://localhost:3000,http://localhost:5173"
    )

    demo_auth_mode: bool = False
    demo_user_id: int = 1
    demo_user_name: str = "Demo User"
    demo_user_roles: str = "learner"
    service_timeout_seconds: float = 5.0

    @property
    def cors_origins_list(self) -> List[str]:
        """Return parsed list of allowed CORS origins."""
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def demo_roles_list(self) -> List[str]:
        """Return parsed list of demo user roles."""
        return [r.strip() for r in self.demo_user_roles.split(",") if r.strip()]


@lru_cache()
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
