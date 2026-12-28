from langchain_core.documents import Document


class ChunkRetriever:
    """Interface to retrieve relevant chunks from the knowledge base or web search."""

    def search(self, query: str, k: int | None=None)->list[Document]:...