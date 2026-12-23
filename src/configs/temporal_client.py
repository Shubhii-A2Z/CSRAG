from requests.packages import target
from configs import get_settings
from temporalio.client import Client


async def get_temporal_client()->Client:
    """Get Temporal client"""
    settings=get_settings()

    return await Client.connect(
        target_host=settings.temporal_host,
        namespace=settings.temporal_namespace
    )