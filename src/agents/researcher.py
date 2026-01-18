"""Researcher agent for information gathering."""

from typing import Any, Dict, List, Optional

from langchain_core.messages import AIMessage, ToolMessage

from .base import BaseAgent
from ..prompts.researcher_prompts import (
    RESEARCHER_SYSTEM_PROMPT,
    RESEARCHER_TASK_PROMPT,
    RESEARCHER_SUMMARY_PROMPT,
)
from ..tools import web_search
from ..utils import get_logger

logger = get_logger(__name__)


class ResearcherAgent(BaseAgent):
    """Researcher agent specialized in gathering information.

    Uses web search tools to find relevant information and synthesizes
    findings into clear summaries.
    """

    def __init__(self, model: Optional[str] = None, temperature: float = 0.5):
        """Initialize the researcher agent.

        Args:
            model: Optional model override.
            temperature: LLM temperature.
        """
        super().__init__(
            name="researcher",
            system_prompt=RESEARCHER_SYSTEM_PROMPT,
            tools=[web_search],
            model=model,
            temperature=temperature,
        )

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process a research task.

        Args:
            state: Current graph state.

        Returns:
            State updates with research results.
        """
        task = state.get("task", "")
        context = self._build_context(state)

        self.logger.info("researcher_processing", task=task[:100])

        # Build research prompt
        prompt = RESEARCHER_TASK_PROMPT.format(
            query=task,
            context=context,
        )

        # Initial research call
        response = self.invoke(prompt, state.get("messages", []))

        # Handle tool calls if present
        if hasattr(response, "tool_calls") and response.tool_calls:
            research_results = self._execute_tool_calls(response.tool_calls)
            summary = self._summarize_findings(research_results)
        else:
            # No tool calls, use the response directly
            summary = response.content

        message = AIMessage(content=f"Research completed:\n\n{summary}")

        return {
            "messages": [message],
            "research_results": [summary],
            "next_agent": "supervisor",
            "team": "supervisor",
        }

    def _build_context(self, state: Dict[str, Any]) -> str:
        """Build context from existing state.

        Args:
            state: Current graph state.

        Returns:
            Context string for the researcher.
        """
        context_parts = []

        if state.get("research_results"):
            context_parts.append(
                f"Previous research:\n" + "\n".join(state["research_results"][-3:])
            )

        if state.get("subtasks"):
            pending = [s for s in state["subtasks"] if s["status"] == "pending"]
            if pending:
                context_parts.append(
                    f"Related subtasks: " + ", ".join(s["description"] for s in pending[:3])
                )

        return "\n\n".join(context_parts) if context_parts else "No prior context."

    def _execute_tool_calls(self, tool_calls: List[Dict]) -> List[str]:
        """Execute tool calls and collect results.

        Args:
            tool_calls: List of tool call specifications.

        Returns:
            List of tool execution results.
        """
        results = []

        for call in tool_calls:
            tool_name = call.get("name", "")
            tool_args = call.get("args", {})

            self.logger.info("executing_tool", tool=tool_name, args=tool_args)

            try:
                if tool_name == "web_search":
                    result = web_search.invoke(tool_args)
                    results.append(result)
                else:
                    results.append(f"Unknown tool: {tool_name}")
            except Exception as e:
                self.logger.error("tool_execution_failed", tool=tool_name, error=str(e))
                results.append(f"Error executing {tool_name}: {str(e)}")

        return results

    def _summarize_findings(self, findings: List[str]) -> str:
        """Summarize research findings.

        Args:
            findings: List of raw research findings.

        Returns:
            Summarized findings string.
        """
        if not findings:
            return "No findings to summarize."

        combined = "\n\n---\n\n".join(findings)

        prompt = RESEARCHER_SUMMARY_PROMPT.format(findings=combined)
        response = self.invoke(prompt)

        return response.content


class ResearchSummarizer(BaseAgent):
    """Agent specialized in summarizing research findings."""

    def __init__(self, model: Optional[str] = None, temperature: float = 0.3):
        """Initialize the summarizer agent.

        Args:
            model: Optional model override.
            temperature: LLM temperature.
        """
        super().__init__(
            name="research_summarizer",
            system_prompt="""You are a research summarizer. Your job is to take raw research
findings and create clear, concise summaries that highlight the most important information.""",
            tools=None,
            model=model,
            temperature=temperature,
        )

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Summarize research in the state.

        Args:
            state: Current graph state with research results.

        Returns:
            State updates with summary.
        """
        findings = state.get("search_results", [])

        if not findings:
            return {
                "summary": "No research findings to summarize.",
            }

        combined = "\n\n".join(findings)
        prompt = f"""Summarize the following research findings:

{combined}

Provide a clear, organized summary with:
1. Key findings
2. Important details
3. Sources cited"""

        response = self.invoke(prompt)

        return {
            "summary": response.content,
            "sources": self._extract_sources(combined),
        }

    def _extract_sources(self, text: str) -> List[str]:
        """Extract URLs/sources from text.

        Args:
            text: Text containing potential URLs.

        Returns:
            List of extracted URLs.
        """
        import re

        url_pattern = r"https?://[^\s<>\"{}|\\^`\[\]]+"
        urls = re.findall(url_pattern, text)
        return list(set(urls))
