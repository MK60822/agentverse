from models import SearchResponse, SearchResult
from utils.logger import get_logger


class GovernmentSearchTool:
    """Searches public web results, biased toward official procedure pages."""

    def __init__(self) -> None:
        self.logger = get_logger(self.__class__.__name__)

    def search(self, query: str, max_results: int = 5) -> SearchResponse:
        self.logger.info("Running government search: %s", query)
        official_query = f"{query} official government procedure"
        try:
            from duckduckgo_search import DDGS

            with DDGS() as ddgs:
                raw_results = list(ddgs.text(official_query, max_results=max_results))
            results = [
                SearchResult(
                    title=item.get("title", "Untitled"),
                    url=item.get("href", ""),
                    snippet=item.get("body", ""),
                )
                for item in raw_results
                if item.get("href")
            ]
            return SearchResponse(query=official_query, results=results)
        except Exception as exc:
            self.logger.exception("Search failed")
            return SearchResponse(
                query=official_query,
                results=[],
                error=f"Search unavailable: {exc}",
            )
