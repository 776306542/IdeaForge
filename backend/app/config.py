from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "IdeaForge"
    debug: bool = True

    database_url: str = "postgresql+asyncpg://ideaforge:ideaforge@localhost:5432/ideaforge"
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "ideaforge123"
    neo4j_enabled: bool = True

    llm_provider: str = "openai"
    llm_model: str = "deepseek-v4-pro"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.deepseek.com"

    max_generations: int = 3
    top_k_ideas: int = 3
    domain_jump_count: int = 3
    rdj_alpha: float = 0.5
    rdj_beta: float = 0.35
    rdj_gamma: float = 0.15
    rdj_temperature: float = 1.2

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
