"""Main orchestration graph for the hierarchical agent system."""

from typing import Any, Dict, Literal, Optional

from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver

from .state import AgentState, create_initial_state
from .research_subgraph import create_research_subgraph
from .coding_subgraph import create_coding_subgraph
from .analysis_subgraph import create_analysis_subgraph
from ..agents.supervisor import SupervisorAgent
from ..config import get_config
from ..utils import get_logger

logger = get_logger(__name__)


def create_supervisor_node(agent: SupervisorAgent):
    """Create a supervisor node function.

    Args:
        agent: SupervisorAgent instance.

    Returns:
        Node function for the graph.
    """

    def supervisor_node(state: AgentState) -> Dict[str, Any]:
        """Execute supervisor decision making.

        Args:
            state: Current agent state.

        Returns:
            State updates with routing decision.
        """
        logger.info(
            "supervisor_node_executing",
            task=state.get("task", "")[:50],
            iteration=state.get("iteration", 0),
        )

        result = agent.process(dict(state))

        return result

    return supervisor_node


def create_research_team_node():
    """Create a research team node that invokes the research subgraph.

    Returns:
        Node function for the graph.
    """
    subgraph = create_research_subgraph()

    def research_team_node(state: AgentState) -> Dict[str, Any]:
        """Execute research subgraph.

        Args:
            state: Current agent state.

        Returns:
            State updates with research results.
        """
        logger.info("research_team_executing", task=state.get("task", "")[:50])

        # Prepare subgraph input
        from .state import ResearchState

        subgraph_state: ResearchState = {
            "messages": state.get("messages", []),
            "query": state.get("task", ""),
            "search_results": [],
            "summary": None,
            "sources": [],
        }

        # Run subgraph
        result = subgraph.invoke(subgraph_state)

        # Map results back to main state
        research_results = []
        if result.get("summary"):
            research_results.append(result["summary"])
        elif result.get("search_results"):
            research_results.extend(result["search_results"])

        return {
            "messages": result.get("messages", []),
            "research_results": research_results,
            "next_agent": "supervisor",
            "team": "supervisor",
        }

    return research_team_node


def create_coding_team_node():
    """Create a coding team node that invokes the coding subgraph.

    Returns:
        Node function for the graph.
    """
    subgraph = create_coding_subgraph()

    def coding_team_node(state: AgentState) -> Dict[str, Any]:
        """Execute coding subgraph.

        Args:
            state: Current agent state.

        Returns:
            State updates with code artifacts.
        """
        logger.info("coding_team_executing", task=state.get("task", "")[:50])

        # Prepare subgraph input
        from .state import CodingState

        subgraph_state: CodingState = {
            "messages": state.get("messages", []),
            "requirement": state.get("task", ""),
            "code": None,
            "language": "python",
            "review_status": "pending",
            "review_comments": None,
            "revision_count": 0,
            "max_revisions": 3,
            "execution_result": None,
            "execution_error": None,
        }

        # Run subgraph
        result = subgraph.invoke(subgraph_state)

        # Create code artifact
        code_artifacts = []
        if result.get("code"):
            code_artifacts.append({
                "code": result["code"],
                "language": result.get("language", "python"),
                "description": state.get("task", "")[:100],
                "review_status": result.get("review_status", "pending"),
                "review_comments": result.get("review_comments"),
                "execution_result": result.get("execution_result"),
            })

        return {
            "messages": result.get("messages", []),
            "code_artifacts": code_artifacts,
            "next_agent": "supervisor",
            "team": "supervisor",
        }

    return coding_team_node


def create_analysis_team_node():
    """Create an analysis team node that invokes the analysis subgraph.

    Returns:
        Node function for the graph.
    """
    subgraph = create_analysis_subgraph()

    def analysis_team_node(state: AgentState) -> Dict[str, Any]:
        """Execute analysis subgraph.

        Args:
            state: Current agent state.

        Returns:
            State updates with analysis results.
        """
        logger.info("analysis_team_executing", task=state.get("task", "")[:50])

        # Prepare subgraph input
        from .state import AnalysisState

        subgraph_state: AnalysisState = {
            "messages": state.get("messages", []),
            "data": None,  # Could be extracted from state if available
            "analysis_type": "general",
            "results": [],
            "insights": None,
        }

        # Run subgraph
        result = subgraph.invoke(subgraph_state)

        # Map results
        analysis_results = result.get("results", [])
        if result.get("insights"):
            analysis_results.append(f"Key Insights:\n{result['insights']}")

        return {
            "messages": result.get("messages", []),
            "analysis_results": analysis_results,
            "next_agent": "supervisor",
            "team": "supervisor",
        }

    return analysis_team_node


def team_router(state: AgentState) -> Literal["research", "coding", "analysis", "end"]:
    """Route to the appropriate team based on supervisor decision.

    Args:
        state: Current agent state.

    Returns:
        Team identifier or 'end'.
    """
    next_agent = state.get("next_agent", "supervisor")
    status = state.get("status", "in_progress")

    logger.info("team_router", next_agent=next_agent, status=status)

    if status in ["completed", "failed"] or next_agent == "end":
        return "end"

    if next_agent == "research":
        return "research"
    elif next_agent == "coding":
        return "coding"
    elif next_agent == "analysis":
        return "analysis"
    else:
        # Default back to supervisor for re-evaluation
        return "end"


def create_main_graph(checkpointer: Optional[SqliteSaver] = None) -> StateGraph:
    """Create the main orchestration graph.

    Flow:
        START -> supervisor -> conditional:
            - "research" -> research_team -> supervisor
            - "coding" -> coding_team -> supervisor
            - "analysis" -> analysis_team -> supervisor
            - "end" -> END

    Args:
        checkpointer: Optional SQLite checkpointer for state persistence.

    Returns:
        Compiled StateGraph for task orchestration.
    """
    logger.info("creating_main_graph")

    # Initialize supervisor
    supervisor = SupervisorAgent()

    # Create graph
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("supervisor", create_supervisor_node(supervisor))
    graph.add_node("research_team", create_research_team_node())
    graph.add_node("coding_team", create_coding_team_node())
    graph.add_node("analysis_team", create_analysis_team_node())

    # Add edges
    graph.add_edge(START, "supervisor")

    # Conditional routing from supervisor
    graph.add_conditional_edges(
        "supervisor",
        team_router,
        {
            "research": "research_team",
            "coding": "coding_team",
            "analysis": "analysis_team",
            "end": END,
        },
    )

    # All teams return to supervisor
    graph.add_edge("research_team", "supervisor")
    graph.add_edge("coding_team", "supervisor")
    graph.add_edge("analysis_team", "supervisor")

    logger.info("main_graph_created")

    # Compile with optional checkpointer
    if checkpointer:
        return graph.compile(checkpointer=checkpointer)
    return graph.compile()


def run_task(
    task: str,
    max_iterations: int = 10,
    use_persistence: bool = False,
    thread_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Run a task through the hierarchical agent system.

    Args:
        task: Task description.
        max_iterations: Maximum iterations before stopping.
        use_persistence: Whether to use SQLite persistence.
        thread_id: Optional thread ID for persistence.

    Returns:
        Final state with results.
    """
    logger.info("running_task", task=task[:100], max_iterations=max_iterations)

    # Create checkpointer if persistence enabled
    checkpointer = None
    if use_persistence:
        config = get_config()
        config.persistence.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        checkpointer = SqliteSaver.from_conn_string(str(config.persistence.sqlite_path))

    # Create graph
    graph = create_main_graph(checkpointer)

    # Create initial state
    initial_state = create_initial_state(task, max_iterations)
    initial_state["messages"] = [HumanMessage(content=task)]

    # Configure thread if using persistence
    config = {}
    if thread_id:
        config["configurable"] = {"thread_id": thread_id}

    # Run graph
    result = graph.invoke(initial_state, config)

    logger.info(
        "task_completed",
        status=result.get("status", "unknown"),
        iterations=result.get("iteration", 0),
    )

    return result


def stream_task(
    task: str,
    max_iterations: int = 10,
):
    """Stream a task through the hierarchical agent system.

    Args:
        task: Task description.
        max_iterations: Maximum iterations.

    Yields:
        State updates as the task progresses.
    """
    logger.info("streaming_task", task=task[:100])

    graph = create_main_graph()

    initial_state = create_initial_state(task, max_iterations)
    initial_state["messages"] = [HumanMessage(content=task)]

    for state_update in graph.stream(initial_state):
        yield state_update
