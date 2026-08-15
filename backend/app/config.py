from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://localhost:5432/health_platform"
    cors_origins: str = "http://localhost:5173"

    # Optional: if set, the extraction pipeline can call out to a real LLM
    # for higher-quality entity extraction. Without it, the rule-based
    # extractor in services/extraction.py is used — this keeps the whole
    # platform working offline / without any API key, which matters for a
    # hackathon demo where wifi or API quota can't be guaranteed.
    anthropic_api_key: str | None = None
    jwt_secret: str = "dev-only-secret-change-in-production"

    class Config:
        env_file = ".env"


settings = Settings()
