from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from functools import lru_cache
import json


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # LLM
    anthropic_api_key: str = ""

    # Salesforce
    salesforce_username: str = ""
    salesforce_password: str = ""
    salesforce_security_token: str = ""
    salesforce_domain: str = "login"

    # News
    news_api_key: str = ""

    # IBM Cloud
    ibm_cloud_api_key: str = ""
    ibm_cloud_project_id: str = ""
    ibm_cloud_iam_url: str = "https://iam.cloud.ibm.com/identity/token"

    # ZoomInfo
    zoominfo_client_id: str = ""
    zoominfo_client_secret: str = ""

    # Seismic
    seismic_tenant: str = ""
    seismic_token: str = ""

    # Database
    database_url: str = "postgresql+asyncpg://prospect:prospect@localhost:5432/prospect_intelligence"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # App
    secret_key: str = "dev-secret-change-in-production"
    environment: str = "development"
    cors_origins: list[str] = ["http://localhost:5173"]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: object) -> object:
        """Accept a comma-separated string from .env in addition to a JSON list."""
        if isinstance(v, str):
            v = v.strip()
            if v.startswith("["):
                return json.loads(v)
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
