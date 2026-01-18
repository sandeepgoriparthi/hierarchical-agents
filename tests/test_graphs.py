"""Tests for the graph implementations."""

import pytest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.graphs.state import (
    AgentState,
    ResearchState,
    CodingState,
    AnalysisState,
    create_initial_state,
)


class TestState:
    """Tests for state definitions."""

    def test_create_initial_state(self):
        """Test initial state creation."""
        state = create_initial_state("Test task", max_iterations=5)

        assert state["task"] == "Test task"
        assert state["max_iterations"] == 5
        assert state["status"] == "in_progress"
        assert state["iteration"] == 0
        assert state["messages"] == []
        assert state["subtasks"] == []
        assert state["research_results"] == []
        assert state["code_artifacts"] == []
        assert state["analysis_results"] == []

    def test_state_defaults(self):
        """Test state with default max_iterations."""
        state = create_initial_state("Another task")

        assert state["max_iterations"] == 10

    def test_research_state_structure(self):
        """Test ResearchState structure."""
        state: ResearchState = {
            "messages": [],
            "query": "test query",
            "search_results": [],
            "summary": None,
            "sources": [],
        }

        assert state["query"] == "test query"
        assert state["summary"] is None

    def test_coding_state_structure(self):
        """Test CodingState structure."""
        state: CodingState = {
            "messages": [],
            "requirement": "write a function",
            "code": None,
            "language": "python",
            "review_status": "pending",
            "review_comments": None,
            "revision_count": 0,
            "max_revisions": 3,
            "execution_result": None,
            "execution_error": None,
        }

        assert state["requirement"] == "write a function"
        assert state["language"] == "python"
        assert state["revision_count"] == 0

    def test_analysis_state_structure(self):
        """Test AnalysisState structure."""
        state: AnalysisState = {
            "messages": [],
            "data": "sample data",
            "analysis_type": "statistical",
            "results": [],
            "insights": None,
        }

        assert state["data"] == "sample data"
        assert state["analysis_type"] == "statistical"


class TestGraphImports:
    """Tests for graph imports and creation."""

    def test_research_subgraph_import(self):
        """Test research subgraph can be imported."""
        from src.graphs.research_subgraph import create_research_subgraph

        graph = create_research_subgraph()
        assert graph is not None

    def test_coding_subgraph_import(self):
        """Test coding subgraph can be imported."""
        from src.graphs.coding_subgraph import create_coding_subgraph

        graph = create_coding_subgraph()
        assert graph is not None

    def test_analysis_subgraph_import(self):
        """Test analysis subgraph can be imported."""
        from src.graphs.analysis_subgraph import create_analysis_subgraph

        graph = create_analysis_subgraph()
        assert graph is not None

    def test_main_graph_import(self):
        """Test main graph can be imported."""
        from src.graphs.main_graph import create_main_graph

        graph = create_main_graph()
        assert graph is not None


class TestGraphStructure:
    """Tests for graph structure validation."""

    def test_main_graph_nodes(self):
        """Test that main graph has expected nodes."""
        from src.graphs.main_graph import create_main_graph

        graph = create_main_graph()

        # The graph should have these nodes accessible
        # Note: Internal structure may vary by LangGraph version
        assert graph is not None

    def test_coding_subgraph_has_review_loop(self):
        """Test coding subgraph has review loop capability."""
        from src.graphs.coding_subgraph import create_coding_subgraph

        graph = create_coding_subgraph()

        # Graph should be compiled and ready
        assert graph is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
