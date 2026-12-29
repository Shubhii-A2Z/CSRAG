from collections.abc import Callable
from pathlib import Path
from uuid import UUID, uuid4

from langchain_core.documents import Document

from configs import get_settings, get_temporal_client
from repositories import VectorRepository
from schemas import PDFSection, ParsedPDF
from services import PDFParserService, SectionChunkerService


class IngestionService:

    def __init__(self):
        self._settings = get_settings()
        self._vector_store_repository = VectorRepository.from_settings()
        self._parser = PDFParserService.from_settings()
        self._chunker = SectionChunkerService.from_settings()
        self._client = get_temporal_client()

    def upload_batch(self, filename: str, content: bytes) -> Path:
        """Upload a file and return its path."""

        safe_name = Path(filename).name.strip()
        upload_directory = Path(self._settings.upload_dir)
        upload_directory.mkdir(parents=True, exist_ok=True)
        destination = upload_directory / safe_name
        destination.write_bytes(content)
        return destination

    def parse_document(self, file_path: Path) -> ParsedPDF:
        """Parse a PDF file using Docling."""

        path = Path(file_path)
        return self._parser.parse(pdf_path=path)

    def chunk_document(
        self,
        sections: list[PDFSection],
        source: str,
    ) -> list[Document]:
        """Chunk parsed PDF sections using Chonkie."""

        return self._chunker.chunk_sections(
            sections=sections,
            source=source,
        )

    def index_documents(
        self,
        documents: list[Document],
        document_id: UUID | None = None,
        index_batch_size: int | None = None,
        callable: Callable[[int, int], None] | None = None,
    ) -> dict:
        """Ensure Qdrant collection exists and index document chunks in batches."""

        batch_size = index_batch_size or self._settings.index_batch_size
        if batch_size <= 0:
            raise ValueError("index_batch_size must be greater than 0")

        doc_id = document_id or uuid4()
        total = len(documents)
        indexed = 0

        if total > 0:
            self._vector_store_repository._ensure_collection()
            for start in range(0, total, batch_size):
                batch = documents[start : start + batch_size]
                self._vector_store_repository.add_documents(
                    document_id=doc_id,
                    documents=batch,
                )
                indexed += len(batch)
                if callable is not None:
                    callable(indexed, total)

        return {
            "document_id": str(doc_id),
            "chunks_indexed": indexed,
        }

    def ingest_file_at_path(
        self,
        file_path: Path,
        source_name: str | None = None,
        index_batch_size: int | None = None,
        callable: Callable[[int, int], None] | None = None,
    ) -> dict:
        """Run the full ingestion pipeline: parse, chunk, and index."""

        path = Path(file_path)
        name = source_name or path.name

        parsed_pdf = self.parse_document(file_path=path)
        documents = self.chunk_document(
            sections=parsed_pdf.sections,
            source=name,
        )
        index_result = self.index_documents(
            documents=documents,
            index_batch_size=index_batch_size,
            callable=callable,
        )

        return {
            "document_id": index_result["document_id"],
            "source": name,
            "sections": len(parsed_pdf.sections),
            "chunks_indexed": index_result["chunks_indexed"],
        }
