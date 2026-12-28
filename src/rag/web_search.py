from typing import Any
from schemas import RetrievedChunk
from langchain_tavily import TavilySearch
from configs import get_tavily_client


class TavilyWebSearch:
    """CRAG web search step via Tavily"""

    def __init__(self):
        self._client: TavilySearch=get_tavily_client()
    

    def search(self, query: str)->list[RetrievedChunk]:
        payload=self._client.invoke({"query": query})
        chunks: list[RetrievedChunk]=[]

        for item in self._result_from_payload(payload):
            url=str(getattr(item, "url", ""))
            content=str(getattr(item, "content", "")).strip()
            title=str(getattr(item, "title", "")).strip()

            if not content:
                continue

            chunks.append(RetrievedChunk(
                content=content,
                source=url,
                section_title=title,
                origin="web"
            ))
        
        return chunks


    def _result_from_payload(self, payload: Any)->list[dict[str, Any]]:
        results=payload.get("results")
        if not isinstance(results, list):
            return []
        return [item for item in results if isinstance(item, dict)]

