from schemas import VERDICT, CHUNK_ORIGIN, SUPPORT_LABEL
from pydantic import BaseModel, ConfigDict, Field, field_validator


class QueryRequest(BaseModel):
    """CSRAG query submitted by client"""

    model_config=ConfigDict(frozen=True)

    query: str=Field(min_length=1)

    @classmethod
    @field_validator("query")
    def query_is_present(cls, value: str)->str:
        text=value.strip()
        if not text:
            raise ValueError("Query is required")
        return text


class QuerySource(BaseModel):
    """Relevent Source Chunks"""

    model_config=ConfigDict(frozen=True)

    content: str
    source: str=""
    section_title: str=""
    document_id: str=""
    origin: CHUNK_ORIGIN="local"


class QueryResponse(BaseModel):
    """CSRAG answer plus the sources used to produce it."""

    model_config=ConfigDict(frozen=True)

    query: str
    answer: str
    abstained: bool
    support: SUPPORT_LABEL | None=None
    verdict: VERDICT | None=None
    sources: list[QuerySource]=Field(default_factory=list)