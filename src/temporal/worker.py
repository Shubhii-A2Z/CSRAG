import asyncio
from configs import get_settings, get_temporal_client
from temporalio.worker import Worker


async def main():
    settings=get_settings()

    client=await get_temporal_client()

    worker=Worker(
        client=client,
        task_queue=settings.temporal_task_queue, # Which task queue will this worker poll on
        workflows=[], # What all workflows the worker has to keep an eye on
        activities=[], # What all activities the worker can run
        max_concurrent_activities=settings.temporal_max_concurrent_activities # Number of activities worker can run in parallel
    )

    await worker.run()


if __name__=="__main__":
    asyncio.run(main())