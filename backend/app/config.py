from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    anthropic_api_key: str = ""
    voyage_api_key: str = ""

    chroma_db_path: str = "./data/chroma_db"
    fastapi_docs_path: str = "./data/fastapi_docs"

    claude_model: str = "claude-sonnet-5"
    condenser_model: str = "claude-haiku-4-5-20251001"

    embed_model: str = "voyage-3-large"
    rerank_model: str = "rerank-2.5"

    cors_allow_origins: str = "http://localhost:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allow_origins.split(",") if origin.strip()]


settings = Settings()
