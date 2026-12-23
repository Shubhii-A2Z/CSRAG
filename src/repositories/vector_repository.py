from uuid import UUID
from qdrant_client.conversions.common_types import VectorParams, Distance
from configs import get_qdrant_client, get_settings
from qdrant_client import QdrantClient
from langchain_qdrant import QdrantVectorStore
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.embeddings import Embeddings
from langchain_core.documents import Document


class VectorRepository:
    """To store chunks into vector db backed by qdrant"""

    def __init__(self, qdrant_client: QdrantClient, collection_name:str, top_k: int, embedding: Embeddings):
        self.qdrant_client=qdrant_client
        self.collection_name=collection_name
        self.top_k=top_k
        self.embedding=embedding

        self.vector_store=QdrantVectorStore(
            client=self.qdrant_client,
            collection_name=collection_name,
            embedding=embedding,
        )


    def _ensure_collection(self)->None:
        """ensure collection exists, create if not."""

        if self.qdrant_client.collection_exists(self.collection_name):
            return
        
        vector_size=len(self.embedding.embed_documents(["dummy_text"])[0])
        self.qdrant_client.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE)
        )


    def add_documents(self, document_id: UUID, documents: list[Document]):
        """
        Add document chunks to Qdrant vector store.
        """
        payload=[]
        for document in documents:
            metadata=dict(document.metadata)
            metadata["document_id"]=document_id
            payload.append(
                Document(page_content=document.page_content, metadata=metadata)
            )
        
        if payload:
            self.vector_store.add_documents(documents=payload)


    def search(self, query: str)->list[Document]:
        """
        Search for similar documents.
        """
        return self.vector_store.similarity_search(query=query, k=self.top_k)


    @classmethod
    def from_settings(cls)->VectorRepository:
        """create vector repo from env settings"""

        settings=get_settings()
        return cls(
            qdrant_client=get_qdrant_client(),
            collection_name=settings.qdrant_collection,
            top_k=settings.top_k_search,
            embedding=HuggingFaceEmbeddings(model_name=settings.embedding_model),
        )

