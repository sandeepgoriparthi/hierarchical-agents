"""Research team subgraph for information gathering."""

from typing import Any, Dict

from langgraph.graph import StateGraph, START, END

from .state import ResearchState
from ..agents.researcher import ResearcherAgent, ResearchSummarizer
from ..utils import get_logger

logger = get_logger(__name__)


def create_researcher_node(agent: ResearcherAgent):
    """Create a researcher node function.

    Args:
        agent: ResearcherAgent instance.

    Returns:
        Node function for the graph.
    """

    def researcher_node(state: ResearchState) -> Dict[str, Any]:
        """Execute research task.

        Args:
            state: Current research state.

        Returns:
            State updates with search results.
        """
        logger.info("researcher_node_executing", query=state.get("query", "")[:50])

        # Convert ResearchState to dict for agent processing
        result = agent.process(dict(state))

        # Map agent results to ResearchState fields
        return {
            "messages": result.get("messages", []),
            "search_results": result.get("research_results", []),
        }

    return researcher_node


def create_summarizer_node(agent: ResearchSummarizer):
    """Create a summarizer node function.

    Args:
        agent: ResearchSummarizer instance.

    Returns:
        Node function for the graph.
    """

    def summarizer_node(state: ResearchState) -> Dict[str, Any]:
        """Summarize research findings.

        Args:
            state: Current research state.

        Returns:
            State updates with summary.
        """
        logger.info(
            "summarizer_node_executing",
            num_results=len(state.get("search_results", [])),
        )

        result = agent.process(dict(state))

        return {
            "summary": result.get("summary", ""),
            "sources": result.get("sources", []),
        }

    return summarizer_node


def create_research_subgraph() -> StateGraph:
    """Create the research team subgraph.

    Flow:
        START -> researcher -> summarizer -> END

    Returns:
        Compiled StateGraph for research tasks.
    """
    logger.info("creating_research_subgraph")

    # Initialize agents
    researcher = ResearcherAgent()
    summarizer = ResearchSummarizer()

    # Create graph
    graph = StateGraph(ResearchState)

    # Add nodes
    graph.add_node("researcher", create_researcher_node(researcher))
    graph.add_node("summarizer", create_summarizer_node(summarizer))

    # Add edges
    graph.add_edge(START, "researcher")
    graph.add_edge("researcher", "summarizer")
    graph.add_edge("summarizer", END)

    logger.info("research_subgraph_created")

    return graph.compile()


def invoke_research_subgraph(query: str, context: str = "") -> Dict[str, Any]:
    """Invoke the research subgraph with a query.

    Args:
        query: Research query.
        context: Optional context for the research.

    Returns:
        Research results including summary and sources.
    """
    subgraph = create_research_subgraph()

    initial_state: ResearchState = {
        "messages": [],
        "query": query,
        "search_results": [],
        "summary": None,
        "sources": [],
    }

    result = subgraph.invoke(initial_state)

    return {
        "summary": result.get("summary", ""),
        "sources": result.get("sources", []),
        "search_results": result.get("search_results", []),
    }
