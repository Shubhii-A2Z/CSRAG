from langchain_core.documents.base import Document
from schemas import RetrievedChunk
from chonkie import SentenceChunker
from rag import DecisionGateway, TavilyWebSearch, ChunkRetriever, GraphState


# Sentence Chunker for stripping the chunks into sentences for CRAG step
_SENTENCE_CHUNKER=SentenceChunker(
    tokenizer="character",
    chunk_size=1,
    chunk_overlap=0,
    min_characters_per_sentence=1,
    min_sentences_per_chunk=1
)


class CRAGNodes:

    def __init__(
        self,
        *,
        retriever: ChunkRetriever,
        decisions: DecisionGateway,
        web_search: TavilyWebSearch | None=None
    ):
        self._retriever=retriever
        self._decisions=decisions
        self._web_search=web_search


    def fetch_chunks(self, state: GraphState)->GraphState:
        """CRAG Fetch: retrieve local chunks for the current query."""

        query=self._find_rewritten_query(state)
        chunks=[self._from_documents(document) for document in self._retriever.search(query)]

        return state.model_copy(
            update={
                "documents": chunks,
            }
        )


    def grade_chunk(self, state: GraphState)->GraphState:
        """CRAG grade: score the retrieved chunks and set the final verdict"""

        query=self._find_rewritten_query(state)
        chunks=[document.content for document in state.documents]

        # Ask model to decide if chunks are relevant using decisions api
        result=self._decisions.grade_chunks(query=query, chunks=chunks)

        # If verdict is incorrect, we remove all the documents from the state
        documents=[] if result.verdict=="incorrect" else list(state.documents)

        return state.model_copy(
            update={
                "verdict": result.verdict,
                "documents": documents
            }
        )
    

    def expand_with_web(self, state: GraphState)->GraphState:
        """CRAG web search: add web evidence"""

        if self._web_search is None:
            return state
        query=self._find_rewritten_query(state)

        try:
            web_documents=self._web_search.search(query)
        except Exception:
            return state

        # Append web documents to the langgraph state
        return state.model_copy(
            update={
                "documents": [*state.documents, *web_documents]
            }
        )


    def refine_context(self, state: GraphState)->GraphState:
        """CRAG refine: keep only the strips that help answer the query"""

        sentences=self._strip_sentences(documents=state.documents)
        if not sentences:
            return state
        
        query=self._find_rewritten_query(state)
        decisions=self._decisions.keep_strips(query=query, answer="", strips=sentences)

        # Filter strips that the model wants to keep
        kept_strips=[
            sentences[decision.index]
            for decision in decisions
            if decision.keep and 0<=decision.index<len(sentences)
        ]

        return state.model_copy(
            update={
                "refined_context": " ".join(kept_strips)
            }
        )


    def _strip_sentences(self, documents: list[RetrievedChunk])->list[str]:
        strips: list[str]=[]

        for document in documents:
            for strip in _SENTENCE_CHUNKER.chunk(document.content):
                strip_text=strip.text.strip()
                if strip_text:
                    strips.append(strip_text)
        
        return strips


    def _from_documents(self, document: Document)->RetrievedChunk:
        return RetrievedChunk(
            content=document.page_content,
            source=document.metadata.get("source", ""),
            section_title=document.metadata.get("title", ""),
            origin="local"
        )


    def _find_rewritten_query(self, state: GraphState)->str:
        """Prefer a re-written query over the original one"""

        rewritten=(state.rewritten_query or "").strip()
        if rewritten:
            return rewritten
        return state.query.strip()
