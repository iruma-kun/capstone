from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "FAP Copilot"
    database_url: str = "sqlite:///./fap.db"
    secret_key: str = "dev-only-secret-change-me"
    access_token_expire_minutes: int = 480
    llm_provider: str = "litert"
    llm_base_url: str = "http://host.docker.internal:8080/v1"
    llm_model: str = "medgemma-2-e4b"
    llm_api_key: str = "local-no-key"
    llm_timeout_seconds: int = 120
    llm_mock_mode: bool = False
    upload_dir: str = "./data/uploads"
    max_upload_mb: int = 10
    max_notes_chars: int = 20000

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
