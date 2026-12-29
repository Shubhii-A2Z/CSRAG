from pydantic import Field, field_validator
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
        populate_by_name=True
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
    
    gemini_api_key: str=""

    chat_model: str=""
    memory_model: str=""
    summarization_model: str=""
    embedding_model: str=""

    answer_model: str=""
    rewrite_model: str=""

    temporal_host: str=""
    temporal_namespace: str=""
    temporal_task_queue: str=""
    temporal_max_concurrent_activities: int=4

    upload_dir: str=Field(default="./data/uploads", alias="CSRAG_UPLOAD_DIR")

    pdf_max_pages: int=Field(default=500, alias="CSRAG_PDF_MAX_PAGES")
    pdf_max_file_size_mb: int=Field(default=50, alias="CSRAG_PDF_MAX_FILE_SIZE_MB")
    pdf_do_ocr: bool=Field(default=False, alias="CSRAG_PDF_DO_OCR")

    chunk_size_words: int=Field(default=600, alias="CSRAG_CHUNK_SIZE_WORDS")
    chunk_overlap_words: int=Field(default=100, alias="CSRAG_CHUNK_OVERLAP_WORDS")
    index_batch_size: int=Field(default=64, alias="CSRAG_INDEX_BATCH_SIZE")

    qdrant_url: str=""
    qdrant_collection: str=Field(default="documents", alias="CSRAG_QDRANT_COLLECTION")
    top_k_search: int=Field(default=10, alias="CSRAG_TOP_K_SEARCH")

    grade_upper_threshold: float=Field(default=0.7, alias="CSRAG_GRADE_UPPER_THRESHOLD")
    grade_lower_threshold: float=Field(default=0.3, alias="CSRAG_GRADE_LOWER_THRESHOLD")
    sentence_keep_threshold: float=Field(default=0.5, alias="CSRAG_SENTENCE_KEEP_THRESHOLD")
    utility_threshold: float=Field(default=0.5, alias="CSRAG_UTILITY_THRESHOLD")

    tavily_api_key: str=""

    @field_validator("pdf_max_pages", "pdf_max_file_size_mb")
    @classmethod
    def pdf_limits_are_positive(cls, value: int)->int:
        if value>0:
            return value
        raise ValueError(f"Must be greater than 0")
    
    @field_validator("chunk_size_words", "chunk_overlap_words")
    @classmethod
    def chunk_sizes_are_positive(cls, value: int)->int:
        if value>0:
            return value
        raise ValueError(f"Must be greater than 0")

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