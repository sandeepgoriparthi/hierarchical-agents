"""State definitions for the hierarchical agent system."""

from typing import TypedDict, Annotated, Optional, Literal, List
import operator

from langchain_core.messages import BaseMessage


def add_messages(left: List[BaseMessage], right: List[BaseMessage]) -> List[BaseMessage]:
    """Reducer that appends messages to the list."""
    return left + right


def increment(current: int, new: int) -> int:
    """Reducer that increments the iteration counter."""
    return current + 1


class SubTask(TypedDict):
    """Represents a subtask to be completed."""

    id: str
    description: str
    team: str
    status: Literal["pending", "in_progress", "completed", "failed"]
    result: Optional[str]


class CodeArtifact(TypedDict):
    """Represents a code artifact produced by the coding team."""

    code: str
    language: str
    description: str
    review_status: Literal["pending", "approved", "needs_revision"]
    review_comments: Optional[str]
    execution_result: Optional[str]


class AgentState(TypedDict):
    """Main state schema for the hierarchical agent system.

    This state is shared across all agents and subgraphs.
    """

    # Core message history
    messages: Annotated[List[BaseMessage], add_messages]

    # Task management
    task: str
    subtasks: Annotated[List[SubTask], operator.add]
    current_subtask: Optional[str]

    # Routing
    next_agent: str
    team: Literal["research", "coding", "analysis", "supervisor"]

    # Results aggregation
    research_results: Annotated[List[str], operator.add]
    code_artifacts: Annotated[List[CodeArtifact], operator.add]
    analysis_results: Annotated[List[str], operator.add]

    # Execution tracking
    iteration: Annotated[int, increment]
    max_iterations: int
    errors: Annotated[List[str], operator.add]

    # Final output
    final_answer: Optional[str]
    status: Literal["in_progress", "completed", "failed"]


class ResearchState(TypedDict):
    """State for the research subgraph."""

    messages: Annotated[List[BaseMessage], add_messages]
    query: str
    search_results: Annotated[List[str], operator.add]
    summary: Optional[str]
    sources: Annotated[List[str], operator.add]


class CodingState(TypedDict):
    """State for the coding subgraph."""

    messages: Annotated[List[BaseMessage], add_messages]
    requirement: str
    code: Optional[str]
    language: str
    review_status: Literal["pending", "approved", "needs_revision"]
    review_comments: Optional[str]
    revision_count: int
    max_revisions: int
    execution_result: Optional[str]
    execution_error: Optional[str]


class AnalysisState(TypedDict):
    """State for the analysis subgraph."""

    messages: Annotated[List[BaseMessage], add_messages]
    data: Optional[str]
    analysis_type: str
    results: Annotated[List[str], operator.add]
    insights: Optional[str]


def create_initial_state(task: str, max_iterations: int = 10) -> AgentState:
    """Create an initial state for a new task.

    Args:
        task: The task description.
        max_iterations: Maximum iterations before stopping.

    Returns:
        Initialized AgentState.
    """
    return AgentState(
        messages=[],
        task=task,
        subtasks=[],
        current_subtask=None,
        next_agent="supervisor",
        team="supervisor",
        research_results=[],
        code_artifacts=[],
        analysis_results=[],
        iteration=0,
        max_iterations=max_iterations,
        errors=[],
        final_answer=None,
        status="in_progress",
    )
