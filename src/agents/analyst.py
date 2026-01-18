"""Analyst agent for data analysis."""

from typing import Any, Dict, List, Optional

from langchain_core.messages import AIMessage

from .base import BaseAgent
from ..tools import calculate, execute_python
from ..utils import get_logger

logger = get_logger(__name__)


class AnalystAgent(BaseAgent):
    """Analyst agent specialized in data analysis.

    Performs calculations, analyzes data, and derives insights.
    Uses calculator and code execution tools for analysis.
    """

    def __init__(self, model: Optional[str] = None, temperature: float = 0.4):
        """Initialize the analyst agent.

        Args:
            model: Optional model override.
            temperature: LLM temperature.
        """
        super().__init__(
            name="analyst",
            system_prompt="""You are a Data Analysis Specialist agent focused on analyzing data and deriving insights.

Your capabilities:
- Perform mathematical calculations
- Analyze datasets and patterns
- Statistical analysis
- Generate insights and recommendations
- Explain findings clearly

Guidelines:
1. Understand the analysis requirements
2. Use appropriate tools for calculations
3. Validate your results
4. Present findings clearly with supporting data
5. Highlight key insights and recommendations

When analyzing:
- Start with data exploration
- Identify patterns and anomalies
- Support conclusions with evidence
- Suggest actionable insights""",
            tools=[calculate, execute_python],
            model=model,
            temperature=temperature,
        )

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process an analysis task.

        Args:
            state: Current graph state.

        Returns:
            State updates with analysis results.
        """
        task = state.get("task", "")
        data = state.get("data")
        analysis_type = state.get("analysis_type", "general")

        self.logger.info(
            "analyst_processing",
            task=task[:100],
            has_data=bool(data),
            analysis_type=analysis_type,
        )

        # Build analysis prompt
        prompt = self._build_analysis_prompt(task, data, analysis_type, state)

        # Get initial analysis
        response = self.invoke(prompt, state.get("messages", []))

        # Handle any tool calls
        if hasattr(response, "tool_calls") and response.tool_calls:
            tool_results = self._execute_tool_calls(response.tool_calls)
            analysis = self._synthesize_analysis(response.content, tool_results)
        else:
            analysis = response.content

        # Extract key insights
        insights = self._extract_insights(analysis)

        message = AIMessage(content=f"Analysis Complete:\n\n{analysis}")

        return {
            "messages": [message],
            "analysis_results": [analysis],
            "insights": insights,
            "next_agent": "supervisor",
            "team": "supervisor",
        }

    def _build_analysis_prompt(
        self,
        task: str,
        data: Optional[str],
        analysis_type: str,
        state: Dict[str, Any],
    ) -> str:
        """Build the analysis prompt.

        Args:
            task: Analysis task description.
            data: Data to analyze (if any).
            analysis_type: Type of analysis requested.
            state: Current state for context.

        Returns:
            Formatted prompt string.
        """
        prompt_parts = [
            f"Perform the following analysis task:\n{task}",
        ]

        if data:
            prompt_parts.append(f"\nData:\n{data}")

        prompt_parts.append(f"\nAnalysis Type: {analysis_type}")

        # Add context from research if available
        if state.get("research_results"):
            prompt_parts.append(
                "\nRelevant Research:\n" + "\n".join(state["research_results"][-2:])
            )

        prompt_parts.append(
            "\n\nProvide your analysis with:\n"
            "1. Methodology used\n"
            "2. Key findings\n"
            "3. Supporting calculations or data\n"
            "4. Conclusions and insights\n"
            "5. Recommendations (if applicable)"
        )

        return "\n".join(prompt_parts)

    def _execute_tool_calls(self, tool_calls: List[Dict]) -> List[str]:
        """Execute tool calls for analysis.

        Args:
            tool_calls: List of tool call specifications.

        Returns:
            List of tool results.
        """
        results = []

        for call in tool_calls:
            tool_name = call.get("name", "")
            tool_args = call.get("args", {})

            self.logger.info("executing_analysis_tool", tool=tool_name)

            try:
                if tool_name == "calculate":
                    result = calculate.invoke(tool_args)
                elif tool_name == "execute_python":
                    result = execute_python.invoke(tool_args)
                else:
                    result = f"Unknown tool: {tool_name}"
                results.append(f"{tool_name}: {result}")
            except Exception as e:
                self.logger.error(
                    "tool_execution_failed",
                    tool=tool_name,
                    error=str(e),
                )
                results.append(f"Error in {tool_name}: {str(e)}")

        return results

    def _synthesize_analysis(self, initial_analysis: str, tool_results: List[str]) -> str:
        """Synthesize analysis with tool results.

        Args:
            initial_analysis: Initial analysis from LLM.
            tool_results: Results from tool executions.

        Returns:
            Synthesized analysis string.
        """
        if not tool_results:
            return initial_analysis

        synthesis_prompt = f"""Based on your initial analysis and the following calculation results,
provide a comprehensive analysis:

Initial Analysis:
{initial_analysis}

Calculation Results:
{chr(10).join(tool_results)}

Provide an updated analysis incorporating these results:"""

        response = self.invoke(synthesis_prompt)
        return response.content

    def _extract_insights(self, analysis: str) -> str:
        """Extract key insights from analysis.

        Args:
            analysis: Full analysis text.

        Returns:
            Key insights summary.
        """
        # Simple extraction prompt
        prompt = f"""Extract 3-5 key insights from the following analysis.
Be concise and focus on actionable findings:

{analysis}

Key Insights:"""

        response = self.invoke(prompt)
        return response.content
