from typing import Literal
from pydantic import BaseModel, ConfigDict


CHUNK_ORIGIN=Literal["web", "local"]


class RetrievedChunk(BaseModel):

    model_config=ConfigDict(frozen=True)

    content: str
    source: str=""
    section_title: str=""
    document_id: str=""
    origin: CHUNK_ORIGIN=CHUNK_ORIGIN["local"]