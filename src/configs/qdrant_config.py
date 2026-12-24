from utils import get_logger
from configs import get_settings
from qdrant_client import QdrantClient

logger=get_logger(__name__)

def get_qdrant_client()->QdrantClient:
    """Create qdrant client for application"""

    settings=get_settings()
    logger.info(f"Initializing QDrant client with url: {settings.qdrant_url}")

    return QdrantClient(
        url=settings.qdrant_url
    )