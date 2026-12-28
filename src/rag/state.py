from schemas import VERDICT, SUPPORT_LABEL, RetrievedChunk
from pydantic import BaseModel, Field, ConfigDict


class GraphState(BaseModel):
    """
    State definition for the RAG graph.
    This is used to pass data between langgraph nodes.
    """

    model_config=ConfigDict(frozen=True, extra="ignore")

    query: str=""
    needs_retrieval: bool | None=None
    verdict: VERDICT | None=None
    support: SUPPORT_LABEL | None=None
    usefulness_sufficient: bool | None=None
    rewritten_query: str | None=None
    seen_queries: list[str]=Field(default_factory=list)
    loop_count: int=0
    max_loops: int=3 # max loops to prevent infinite loops (Can be taken from env variable)
    documents: list[RetrievedChunk]=Field(default_factory=list)
    refined_context: str
    answer: str=""
    abstained: bool | None=None