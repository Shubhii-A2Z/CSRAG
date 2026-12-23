from configs import get_settings
from qdrant_client import QdrantClient


def get_qdrant_client()->QdrantClient:
    """Create qdrant client for application"""

    settings=get_settings()
    return QdrantClient(
        url=settings.qdrant_url
    )