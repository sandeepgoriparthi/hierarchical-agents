"""Supervisor agent for orchestrating the hierarchical system."""

import re
from typing import Any, Dict, List, Literal, Optional

from langchain_core.messages import AIMessage, HumanMessage

from .base import BaseAgent
from ..prompts.supervisor_prompts import (
    SUPERVISOR_SYSTEM_PROMPT,
    SUPERVISOR_ROUTING_PROMPT,
    SUPERVISOR_SYNTHESIS_PROMPT,
)
from ..utils import get_logger, format_messages

logger = get_logger(__name__)


class SupervisorAgent(BaseAgent):
    """Supervisor agent that routes tasks and synthesizes results.

    The supervisor is the main orchestrator of the hierarchical system.
    It analyzes tasks, routes them to appropriate teams, and synthesizes
    final answers from the collected results.
    """

    def __init__(self, model: Optional[str] = None, temperature: float = 0.3):
        """Initialize the supervisor agent.

        Args:
            model: Optional model override.
            temperature: LLM temperature (lower for more deterministic routing).
        """
        super().__init__(
            name="supervisor",
            system_prompt=SUPERVISOR_SYSTEM_PROMPT,
            tools=None,  # Supervisor doesn't use tools directly
            model=model,
            temperature=temperature,
        )

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process state and decide next action.

        Args:
            state: Current graph state.

        Returns:
            State updates with routing decision.
        """
        self.logger.info("supervisor_processing", task=state.get("task", "")[:100])

        # Check if we've exceeded max iterations
        if state.get("iteration", 0) >= state.get("max_iterations", 10):
            return self._handle_max_iterations(state)

        # Decide next action
        decision = self._make_routing_decision(state)

        if decision == "complete":
            return self._synthesize_final_answer(state)
        elif decision == "fail":
            return self._handle_failure(state)
        else:
            return self._route_to_team(state, decision)

    def _make_routing_decision(self, state: Dict[str, Any]) -> str:
        """Decide which team should handle the next subtask.

        Args:
            state: Current graph state.

        Returns:
            Decision string: 'research', 'coding', 'analysis', 'complete', or 'fail'.
        """
        # Format recent messages for context
        recent_messages = state.get("messages", [])[-5:]
        messages_str = format_messages(recent_messages) if recent_messages else "None"

        # Build routing prompt
        prompt = SUPERVISOR_ROUTING_PROMPT.format(
            task=state.get("task", "No task specified"),
            research_count=len(state.get("research_results", [])),
            code_count=len(state.get("code_artifacts", [])),
            analysis_count=len(state.get("analysis_results", [])),
            iteration=state.get("iteration", 0),
            max_iterations=state.get("max_iterations", 10),
            recent_messages=messages_str,
        )

        # Get LLM decision
        response = self.invoke(prompt)
        decision_text = response.content.strip().upper()

        # Parse decision
        if "ROUTE:RESEARCH" in decision_text:
            return "research"
        elif "ROUTE:CODING" in decision_text:
            return "coding"
        elif "ROUTE:ANALYSIS" in decision_text:
            return "analysis"
        elif "COMPLETE" in decision_text:
            return "complete"
        elif "FAIL" in decision_text:
            return "fail"
        else:
            # Default to research if unclear
            self.logger.warning(
                "unclear_routing_decision",
                decision=decision_text[:100],
                defaulting_to="research",
            )
            return "research"

    def _route_to_team(self, state: Dict[str, Any], team: str) -> Dict[str, Any]:
        """Route the task to a specific team.

        Args:
            state: Current graph state.
            team: Team to route to ('research', 'coding', or 'analysis').

        Returns:
            State updates for routing.
        """
        self.logger.info("routing_to_team", team=team)

        message = AIMessage(
            content=f"Routing task to {team} team for processing."
        )

        return {
            "messages": [message],
            "next_agent": team,
            "team": team,
            "iteration": 1,  # Will be incremented by reducer
        }

    def _synthesize_final_answer(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Synthesize the final answer from all results.

        Args:
            state: Current graph state.

        Returns:
            State updates with final answer.
        """
        self.logger.info("synthesizing_final_answer")

        # Format results for synthesis
        research = "\n".join(state.get("research_results", [])) or "None"
        code_artifacts = state.get("code_artifacts", [])
        code_str = "\n\n".join(
            f"```{a.get('language', 'text')}\n{a.get('code', '')}\n```"
            for a in code_artifacts
        ) or "None"
        analysis = "\n".join(state.get("analysis_results", [])) or "None"

        # Build synthesis prompt
        prompt = SUPERVISOR_SYNTHESIS_PROMPT.format(
            task=state.get("task", ""),
            research_results=research,
            code_artifacts=code_str,
            analysis_results=analysis,
        )

        # Get synthesized answer
        response = self.invoke(prompt)
        final_answer = response.content

        message = AIMessage(content=f"Task completed. Final answer:\n\n{final_answer}")

        return {
            "messages": [message],
            "final_answer": final_answer,
            "status": "completed",
            "next_agent": "end",
        }

    def _handle_max_iterations(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Handle the case when max iterations is reached.

        Args:
            state: Current graph state.

        Returns:
            State updates for iteration limit.
        """
        self.logger.warning("max_iterations_reached")

        # Try to synthesize whatever we have
        partial_answer = self._synthesize_final_answer(state)
        partial_answer["status"] = "completed"  # Mark as completed with partial results
        partial_answer["errors"] = [
            f"Reached maximum iterations ({state.get('max_iterations', 10)}). "
            "Results may be incomplete."
        ]

        return partial_answer

    def _handle_failure(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Handle task failure.

        Args:
            state: Current graph state.

        Returns:
            State updates for failure.
        """
        self.logger.error("task_failed", task=state.get("task", "")[:100])

        message = AIMessage(
            content="Unable to complete the task. Please review the errors and try again."
        )

        return {
            "messages": [message],
            "status": "failed",
            "next_agent": "end",
            "errors": ["Task could not be completed by the agent system."],
        }
