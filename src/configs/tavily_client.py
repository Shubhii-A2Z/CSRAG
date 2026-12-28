from utils import get_logger
from langchain_tavily._utilities import TavilySearchAPIWrapper
from configs import get_settings
from langchain_tavily import TavilySearch

logger=get_logger(__name__)

def get_tavily_client()->TavilySearch:

    settings=get_settings()
    logger.info(f"Initializing Tavily Web Search Client")

    return TavilySearch(
        max_results=5,
        api_wrapper=TavilySearchAPIWrapper(tavily_api_key=settings.tavily_api_key)
    )