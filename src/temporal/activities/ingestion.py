from pathlib import Path
from uuid import UUID

from langchain_core.documents import Document
from temporalio import activity

from configs import get_settings
from schemas import PDFSection
from services import IngestionService


@activity.defn(name="ingest_file_activity")
async def ingest_file_activity(
    local_path: str,
    file_name: str,
    batch_size: int | None = None,
) -> int:
    """Temporal activity to run the full ingestion pipeline for a file."""

    settings = get_settings()
    batch_size = batch_size or settings.index_batch_size

    activity.logger.info(
        f"Ingesting {file_name} from {local_path} with batch size {batch_size}"
    )

    def _heartbeat(indexed: int, total: int) -> None:
        activity.heartbeat(f"Indexed {indexed}/{total} chunks")

    service = IngestionService()
    result = service.ingest_file_at_path(
        file_path=Path(local_path),
        source_name=file_name,
        index_batch_size=batch_size,
        callable=_heartbeat,
    )

    chunks_indexed = int(result["chunks_indexed"])
    activity.logger.info(
        f"Finished ingesting {file_name}: {chunks_indexed} chunks indexed"
    )
    return chunks_indexed


@activity.defn(name="parse_document_activity")
async def parse_document_activity(local_path: str) -> dict:
    """Temporal activity to parse a PDF file via Docling."""

    activity.logger.info(f"Parsing PDF from {local_path}")

    service = IngestionService()
    parsed = service.parse_document(file_path=Path(local_path))

    sections = [
        {"title": section.title, "content": section.content}
        for section in parsed.sections
    ]
    activity.logger.info(
        f"Parsed {len(sections)} sections from {local_path}"
    )
    return {
        "raw_text": parsed.raw_text,
        "sections": sections,
        "source": parsed.source,
    }


@activity.defn(name="chunk_document_activity")
async def chunk_document_activity(
    sections: list[dict],
    source: str,
) -> list[dict]:
    """Temporal activity to chunk parsed PDF sections via Chonkie."""

    activity.logger.info(
        f"Chunking {len(sections)} sections for {source}"
    )

    pdf_sections = [
        PDFSection(title=section["title"], content=section["content"])
        for section in sections
    ]
    service = IngestionService()
    documents = service.chunk_document(sections=pdf_sections, source=source)

    chunks = [
        {"page_content": doc.page_content, "metadata": dict(doc.metadata)}
        for doc in documents
    ]
    activity.logger.info(
        f"Created {len(chunks)} chunks for {source}"
    )
    return chunks


@activity.defn(name="index_document_activity")
async def index_document_activity(
    chunks: list[dict],
    document_id: str | None = None,
    batch_size: int | None = None,
) -> int:
    """Temporal activity to index document chunks into Qdrant."""

    settings = get_settings()
    batch_size = batch_size or settings.index_batch_size

    activity.logger.info(
        f"Indexing {len(chunks)} chunks with batch size {batch_size}"
    )

    def _heartbeat(indexed: int, total: int) -> None:
        activity.heartbeat(f"Indexed {indexed}/{total} chunks")

    documents = [
        Document(
            page_content=chunk["page_content"],
            metadata=dict(chunk.get("metadata", {})),
        )
        for chunk in chunks
    ]
    doc_id = UUID(document_id) if document_id else None

    service = IngestionService()
    result = service.index_documents(
        documents=documents,
        document_id=doc_id,
        index_batch_size=batch_size,
        callable=_heartbeat,
    )

    chunks_indexed = int(result["chunks_indexed"])
    activity.logger.info(f"Indexed {chunks_indexed} chunks into Qdrant")
    return chunks_indexed
