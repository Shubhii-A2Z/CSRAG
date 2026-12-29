from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from temporal.activities.ingestion import (
        chunk_document_activity,
        index_document_activity,
        parse_document_activity,
    )

_DEFAULT_RETRY_POLICY = RetryPolicy(
    initial_interval=timedelta(seconds=5),
    backoff_coefficient=2.0,
    maximum_interval=timedelta(minutes=1),
    maximum_attempts=3,
)


@workflow.defn(name="IngestFileWorkflow")
class IngestFileWorkflow:
    """Temporal workflow that parses, chunks, and indexes a PDF file."""

    @workflow.run
    async def run(
        self,
        local_path: str,
        file_name: str,
        batch_size: int | None = None,
    ) -> int:
        parsed = await workflow.execute_activity(
            parse_document_activity,
            args=[local_path],
            start_to_close_timeout=timedelta(minutes=15),
            retry_policy=_DEFAULT_RETRY_POLICY,
        )

        chunks = await workflow.execute_activity(
            chunk_document_activity,
            args=[parsed["sections"], file_name],
            start_to_close_timeout=timedelta(minutes=10),
            retry_policy=_DEFAULT_RETRY_POLICY,
        )

        chunks_indexed = await workflow.execute_activity(
            index_document_activity,
            args=[chunks, None, batch_size],
            start_to_close_timeout=timedelta(minutes=15),
            heartbeat_timeout=timedelta(minutes=2),
            retry_policy=_DEFAULT_RETRY_POLICY,
        )

        return chunks_indexed
