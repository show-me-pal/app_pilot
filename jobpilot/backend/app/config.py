"""Central configuration. All secrets come from environment variables."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Database ---
    database_url: str = "postgresql+psycopg://jobpilot:jobpilot@db:5432/jobpilot"

    # --- Anthropic (resume/cover-letter tailoring + match scoring) ---
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-5-20250929"

    # --- Job sources ---
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    adzuna_country: str = "us"          # us, gb, au, de, ...
    usajobs_api_key: str = ""
    usajobs_email: str = ""             # USAJobs requires a contact email header
    themuse_api_key: str = ""           # optional; raises rate limit if set

    # --- App behaviour ---
    cors_origins: str = "http://localhost:5173"
    ingest_results_per_source: int = 50
    min_score_to_keep: int = 40         # drop obviously-irrelevant matches

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
