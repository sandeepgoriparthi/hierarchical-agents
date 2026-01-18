"""Web search tool using DuckDuckGo."""

from typing import List, Optional

from langchain_core.tools import tool

from ..utils import get_logger

logger = get_logger(__name__)


@tool
def web_search(query: str, max_results: int = 5) -> str:
    """Search the web for information using DuckDuckGo.

    Args:
        query: The search query string.
        max_results: Maximum number of results to return (default 5).

    Returns:
        Formatted string containing search results with titles, URLs, and snippets.
    """
    try:
        from duckduckgo_search import DDGS

        logger.info("web_search_started", query=query, max_results=max_results)

        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))

        if not results:
            return f"No results found for query: {query}"

        formatted_results = []
        for i, result in enumerate(results, 1):
            title = result.get("title", "No title")
            url = result.get("href", "No URL")
            snippet = result.get("body", "No description")
            formatted_results.append(
                f"{i}. **{title}**\n   URL: {url}\n   {snippet}"
            )

        output = f"Search results for '{query}':\n\n" + "\n\n".join(formatted_results)
        logger.info("web_search_completed", query=query, num_results=len(results))
        return output

    except ImportError:
        logger.error("duckduckgo_search_not_installed")
        return "Error: duckduckgo-search package is not installed. Run: pip install duckduckgo-search"
    except Exception as e:
        logger.error("web_search_failed", query=query, error=str(e))
        return f"Error performing search: {str(e)}"


@tool
def web_search_news(query: str, max_results: int = 5) -> str:
    """Search for recent news articles using DuckDuckGo.

    Args:
        query: The news search query.
        max_results: Maximum number of results to return.

    Returns:
        Formatted string containing news results.
    """
    try:
        from duckduckgo_search import DDGS

        logger.info("news_search_started", query=query)

        with DDGS() as ddgs:
            results = list(ddgs.news(query, max_results=max_results))

        if not results:
            return f"No news results found for query: {query}"

        formatted_results = []
        for i, result in enumerate(results, 1):
            title = result.get("title", "No title")
            url = result.get("url", "No URL")
            date = result.get("date", "Unknown date")
            source = result.get("source", "Unknown source")
            snippet = result.get("body", "No description")
            formatted_results.append(
                f"{i}. **{title}**\n   Source: {source} | Date: {date}\n   URL: {url}\n   {snippet}"
            )

        output = f"News results for '{query}':\n\n" + "\n\n".join(formatted_results)
        logger.info("news_search_completed", query=query, num_results=len(results))
        return output

    except Exception as e:
        logger.error("news_search_failed", query=query, error=str(e))
        return f"Error searching news: {str(e)}"
