"""Analysis team subgraph for data analysis tasks."""

from typing import Any, Dict

from langgraph.graph import StateGraph, START, END

from .state import AnalysisState
from ..agents.analyst import AnalystAgent
from ..utils import get_logger

logger = get_logger(__name__)


def create_analyst_node(agent: AnalystAgent):
    """Create an analyst node function.

    Args:
        agent: AnalystAgent instance.

    Returns:
        Node function for the graph.
    """

    def analyst_node(state: AnalysisState) -> Dict[str, Any]:
        """Perform analysis task.

        Args:
            state: Current analysis state.

        Returns:
            State updates with analysis results.
        """
        logger.info(
            "analyst_node_executing",
            analysis_type=state.get("analysis_type", "general"),
            has_data=bool(state.get("data")),
        )

        # Build task from state
        task = _build_task_from_state(state)

        # Create a combined state for agent processing
        agent_state = {
            "task": task,
            "data": state.get("data"),
            "analysis_type": state.get("analysis_type", "general"),
            "messages": state.get("messages", []),
        }

        result = agent.process(agent_state)

        return {
            "messages": result.get("messages", []),
            "results": result.get("analysis_results", []),
            "insights": result.get("insights", ""),
        }

    return analyst_node


def _build_task_from_state(state: AnalysisState) -> str:
    """Build a task description from analysis state.

    Args:
        state: Current analysis state.

    Returns:
        Task description string.
    """
    parts = []

    # Get the last human message as the main task
    messages = state.get("messages", [])
    for msg in reversed(messages):
        if hasattr(msg, "content") and msg.content:
            content = msg.content
            if len(content) > 20:  # Looks like a task description
                parts.append(content)
                break

    if not parts:
        parts.append("Perform data analysis")

    analysis_type = state.get("analysis_type", "general")
    if analysis_type != "general":
        parts.append(f"Analysis type: {analysis_type}")

    return "\n".join(parts)


def create_analysis_subgraph() -> StateGraph:
    """Create the analysis team subgraph.

    Flow:
        START -> analyst -> END

    Returns:
        Compiled StateGraph for analysis tasks.
    """
    logger.info("creating_analysis_subgraph")

    # Initialize agent
    analyst = AnalystAgent()

    # Create graph
    graph = StateGraph(AnalysisState)

    # Add nodes
    graph.add_node("analyst", create_analyst_node(analyst))

    # Add edges
    graph.add_edge(START, "analyst")
    graph.add_edge("analyst", END)

    logger.info("analysis_subgraph_created")

    return graph.compile()


def invoke_analysis_subgraph(
    task: str,
    data: str = None,
    analysis_type: str = "general",
) -> Dict[str, Any]:
    """Invoke the analysis subgraph with a task.

    Args:
        task: Analysis task description.
        data: Optional data to analyze.
        analysis_type: Type of analysis to perform.

    Returns:
        Analysis results including insights.
    """
    from langchain_core.messages import HumanMessage

    subgraph = create_analysis_subgraph()

    initial_state: AnalysisState = {
        "messages": [HumanMessage(content=task)],
        "data": data,
        "analysis_type": analysis_type,
        "results": [],
        "insights": None,
    }

    result = subgraph.invoke(initial_state)

    return {
        "results": result.get("results", []),
        "insights": result.get("insights", ""),
    }
