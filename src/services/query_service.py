from rag import CSRAGGraph, GraphState
from schemas import QueryResponse, RetrievedChunk, QuerySource
from langgraph.graph.state import CompiledStateGraph


class QueryService:

    def __init__(self, graph: CompiledStateGraph, csrag_graph: CSRAGGraph):
        self._graph=graph
        self._csrag_graph=csrag_graph
    

    def ask(self, query: str)->QueryResponse:
        text=query.strip()
        if not text:
            raise ValueError("Query is required")
        state=self._csrag_graph.invoke_graph(self._graph, text)
    

    def _to_response(self, state: GraphState)->QueryResponse:
        return QueryResponse(
            query=state.query,
            answer=state.answer,
            abstained=state.abstained,
            support=state.support,
            verdict=state.verdict,
            sources=[self._to_source(chunk) for chunk in state.documents]
        )
    

    def _to_source(self, chunk: RetrievedChunk)->QuerySource:
        return QuerySource(
            content=chunk.content,
            source=chunk.source,
            section_title=chunk.section_title,
            document_id=chunk.document_id,
            origin=chunk.origin
        )