from functools import lru_cache
from pydantic_settings import SettingsConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Env settings for the application
    Automatically reads configurations from environment variables and validate them at runtime.
    """

    # Loading the configs from .env file
    model_config=SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    postgres_user: str=""
    postgres_password: str=""
    postgres_db: str=""
    postgres_host: str="localhost"
    postgres_port: str="5433"

    postgres_pool_min_size: int=1 # Minimum number of connections to keep open
    postgres_pool_max_size: int=8 # Maximum number of connections to keep open
    postgres_pool_open: bool=True # Whether to open connection pool

    llm_api_key: str=""
    llm_base_url: str=""

    chat_model: str=""
    memory_model: str=""
    summarization_model: str=""

    @property
    def database_url(self)->str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}"
            f"/{self.postgres_db}"
        )
    
    @property
    def sqlalchemy_database_url(self) -> str:
        return self.database_url.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1
        )
    
    @property
    def postgres_row_factory(self):
        from psycopg.rows import dict_row

        return dict_row


@lru_cache
def get_settings()->Settings:
    settings=Settings()
    return settings