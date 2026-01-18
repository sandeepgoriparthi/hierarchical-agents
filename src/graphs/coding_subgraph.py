"""Coding team subgraph for code generation, review, and execution."""

from typing import Any, Dict, Literal

from langgraph.graph import StateGraph, START, END

from .state import CodingState
from ..agents.coder import CoderAgent
from ..agents.reviewer import ReviewerAgent
from ..agents.executor import ExecutorAgent
from ..config import get_config
from ..utils import get_logger

logger = get_logger(__name__)


def create_coder_node(agent: CoderAgent):
    """Create a coder node function.

    Args:
        agent: CoderAgent instance.

    Returns:
        Node function for the graph.
    """

    def coder_node(state: CodingState) -> Dict[str, Any]:
        """Generate or revise code.

        Args:
            state: Current coding state.

        Returns:
            State updates with generated code.
        """
        logger.info(
            "coder_node_executing",
            requirement=state.get("requirement", "")[:50],
            revision_count=state.get("revision_count", 0),
        )

        result = agent.process(dict(state))

        return {
            "messages": result.get("messages", []),
            "code": result.get("code", ""),
            "language": result.get("language", "python"),
            "review_status": "pending",
        }

    return coder_node


def create_reviewer_node(agent: ReviewerAgent):
    """Create a reviewer node function.

    Args:
        agent: ReviewerAgent instance.

    Returns:
        Node function for the graph.
    """

    def reviewer_node(state: CodingState) -> Dict[str, Any]:
        """Review generated code.

        Args:
            state: Current coding state.

        Returns:
            State updates with review results.
        """
        logger.info(
            "reviewer_node_executing",
            code_length=len(state.get("code", "")),
            revision_count=state.get("revision_count", 0),
        )

        result = agent.process(dict(state))

        return {
            "messages": result.get("messages", []),
            "review_status": result.get("review_status", "needs_revision"),
            "review_comments": result.get("review_comments", ""),
        }

    return reviewer_node


def create_executor_node(agent: ExecutorAgent):
    """Create an executor node function.

    Args:
        agent: ExecutorAgent instance.

    Returns:
        Node function for the graph.
    """

    def executor_node(state: CodingState) -> Dict[str, Any]:
        """Execute approved code.

        Args:
            state: Current coding state.

        Returns:
            State updates with execution results.
        """
        logger.info(
            "executor_node_executing",
            code_length=len(state.get("code", "")),
            language=state.get("language", "python"),
        )

        result = agent.process(dict(state))

        return {
            "messages": result.get("messages", []),
            "execution_result": result.get("execution_result"),
            "execution_error": result.get("execution_error"),
        }

    return executor_node


def review_router(state: CodingState) -> Literal["executor", "coder", "end"]:
    """Route based on review status.

    Args:
        state: Current coding state.

    Returns:
        Next node: 'executor' if approved, 'coder' if needs revision, 'end' if max revisions.
    """
    config = get_config()
    review_status = state.get("review_status", "pending")
    revision_count = state.get("revision_count", 0)
    max_revisions = state.get("max_revisions", config.execution.max_code_revisions)

    logger.info(
        "review_router",
        status=review_status,
        revision_count=revision_count,
        max_revisions=max_revisions,
    )

    if review_status == "approved":
        return "executor"
    elif revision_count >= max_revisions:
        logger.warning("max_revisions_reached", revision_count=revision_count)
        return "end"
    else:
        return "coder"


def increment_revision(state: CodingState) -> Dict[str, Any]:
    """Increment revision counter before returning to coder.

    Args:
        state: Current coding state.

    Returns:
        State update with incremented revision count.
    """
    return {
        "revision_count": state.get("revision_count", 0) + 1,
    }


def create_coding_subgraph() -> StateGraph:
    """Create the coding team subgraph.

    Flow:
        START -> coder -> reviewer -> conditional:
            - "approved" -> executor -> END
            - "needs_revision" -> increment -> coder -> reviewer -> ...
            - "end" -> END (max revisions reached)

    Returns:
        Compiled StateGraph for coding tasks.
    """
    logger.info("creating_coding_subgraph")

    # Initialize agents
    coder = CoderAgent()
    reviewer = ReviewerAgent()
    executor = ExecutorAgent()

    # Create graph
    graph = StateGraph(CodingState)

    # Add nodes
    graph.add_node("coder", create_coder_node(coder))
    graph.add_node("reviewer", create_reviewer_node(reviewer))
    graph.add_node("executor", create_executor_node(executor))
    graph.add_node("increment_revision", increment_revision)

    # Add edges
    graph.add_edge(START, "coder")
    graph.add_edge("coder", "reviewer")

    # Conditional routing after review
    graph.add_conditional_edges(
        "reviewer",
        review_router,
        {
            "executor": "executor",
            "coder": "increment_revision",
            "end": END,
        },
    )

    graph.add_edge("increment_revision", "coder")
    graph.add_edge("executor", END)

    logger.info("coding_subgraph_created")

    return graph.compile()


def invoke_coding_subgraph(
    requirement: str,
    language: str = "python",
    max_revisions: int = 3,
) -> Dict[str, Any]:
    """Invoke the coding subgraph with a requirement.

    Args:
        requirement: Code requirement description.
        language: Target programming language.
        max_revisions: Maximum revision attempts.

    Returns:
        Coding results including code, review status, and execution result.
    """
    subgraph = create_coding_subgraph()

    initial_state: CodingState = {
        "messages": [],
        "requirement": requirement,
        "code": None,
        "language": language,
        "review_status": "pending",
        "review_comments": None,
        "revision_count": 0,
        "max_revisions": max_revisions,
        "execution_result": None,
        "execution_error": None,
    }

    result = subgraph.invoke(initial_state)

    return {
        "code": result.get("code", ""),
        "language": result.get("language", language),
        "review_status": result.get("review_status", "pending"),
        "review_comments": result.get("review_comments", ""),
        "execution_result": result.get("execution_result"),
        "execution_error": result.get("execution_error"),
        "revision_count": result.get("revision_count", 0),
    }
