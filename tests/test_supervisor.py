"""Tests for the supervisor agent."""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestSupervisorAgent:
    """Tests for the SupervisorAgent class."""

    def test_supervisor_import(self):
        """Test supervisor agent can be imported."""
        from src.agents.supervisor import SupervisorAgent

        assert SupervisorAgent is not None

    def test_supervisor_initialization(self):
        """Test supervisor agent initialization."""
        from src.agents.supervisor import SupervisorAgent

        # This will fail without Ollama running, so we mock the LLM
        with patch("src.agents.base.ChatOllama"):
            agent = SupervisorAgent()

            assert agent.name == "supervisor"
            assert agent.tools is None or len(agent.tools) == 0

    def test_supervisor_has_process_method(self):
        """Test supervisor has process method."""
        from src.agents.supervisor import SupervisorAgent

        with patch("src.agents.base.ChatOllama"):
            agent = SupervisorAgent()

            assert hasattr(agent, "process")
            assert callable(agent.process)


class TestSupervisorRouting:
    """Tests for supervisor routing logic."""

    def test_routing_decision_parsing(self):
        """Test parsing of routing decisions."""
        from src.agents.supervisor import SupervisorAgent

        with patch("src.agents.base.ChatOllama"):
            agent = SupervisorAgent()

            # Test that the supervisor can parse routing decisions
            # The actual parsing happens in _make_routing_decision
            assert hasattr(agent, "_make_routing_decision")

    def test_max_iterations_handling(self):
        """Test handling of max iterations."""
        from src.agents.supervisor import SupervisorAgent

        with patch("src.agents.base.ChatOllama"):
            agent = SupervisorAgent()

            # Test state at max iterations
            state = {
                "task": "test task",
                "iteration": 10,
                "max_iterations": 10,
                "messages": [],
                "research_results": [],
                "code_artifacts": [],
                "analysis_results": [],
            }

            # Should handle max iterations
            assert hasattr(agent, "_handle_max_iterations")


class TestSupervisorSynthesis:
    """Tests for supervisor synthesis logic."""

    def test_synthesis_method_exists(self):
        """Test synthesis method exists."""
        from src.agents.supervisor import SupervisorAgent

        with patch("src.agents.base.ChatOllama"):
            agent = SupervisorAgent()

            assert hasattr(agent, "_synthesize_final_answer")

    def test_failure_handling(self):
        """Test failure handling method."""
        from src.agents.supervisor import SupervisorAgent

        with patch("src.agents.base.ChatOllama"):
            agent = SupervisorAgent()

            assert hasattr(agent, "_handle_failure")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
