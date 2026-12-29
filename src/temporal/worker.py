from temporal.workflows.ingestion import IngestFileWorkflow
import asyncio
from configs import get_settings, get_temporal_client
from temporalio.worker import Worker

from temporal.activities.ingestion import (
    ingest_file_activity,
    parse_document_activity,
    chunk_document_activity,
    index_document_activity
)


async def main():
    settings=get_settings()

    client=await get_temporal_client()

    worker=Worker(
        client=client,
        task_queue=settings.temporal_task_queue, # Which task queue will this worker poll on
        workflows=[IngestFileWorkflow], # What all workflows the worker has to keep an eye on
        activities=[
            ingest_file_activity,
            parse_document_activity,
            chunk_document_activity,
            index_document_activity
        ], # What all activities the worker can run
        max_concurrent_activities=settings.temporal_max_concurrent_activities # Number of activities worker can run in parallel
    )

    await worker.run()


if __name__=="__main__":
    asyncio.run(main())