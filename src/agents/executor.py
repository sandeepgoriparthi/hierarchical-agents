"""Executor agent for safe code execution."""

from typing import Any, Dict, Optional

from langchain_core.messages import AIMessage

from .base import BaseAgent
from ..tools import execute_python
from ..utils import get_logger

logger = get_logger(__name__)


class ExecutorAgent(BaseAgent):
    """Executor agent specialized in running code safely.

    Executes approved code in a sandboxed environment and reports results.
    """

    def __init__(self, model: Optional[str] = None, temperature: float = 0.1):
        """Initialize the executor agent.

        Args:
            model: Optional model override.
            temperature: LLM temperature (low for consistent execution).
        """
        super().__init__(
            name="executor",
            system_prompt="""You are a Code Executor agent. Your job is to execute code safely
and report the results clearly. You analyze execution output and provide
helpful summaries of what happened.""",
            tools=[execute_python],
            model=model,
            temperature=temperature,
        )

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute code and return results.

        Args:
            state: Current graph state.

        Returns:
            State updates with execution results.
        """
        code = state.get("code", "")
        language = state.get("language", "python")

        self.logger.info(
            "executor_processing",
            code_length=len(code),
            language=language,
        )

        if not code:
            return {
                "messages": [AIMessage(content="No code to execute.")],
                "execution_result": "No code provided",
                "execution_error": None,
            }

        if language.lower() != "python":
            return {
                "messages": [
                    AIMessage(
                        content=f"Cannot execute {language} code. Only Python is supported."
                    )
                ],
                "execution_result": None,
                "execution_error": f"Unsupported language: {language}",
            }

        # Execute the code
        result = self._execute_code(code)

        # Analyze and format the result
        analysis = self._analyze_result(code, result)

        message = AIMessage(content=f"Execution Result:\n\n{analysis}")

        # Determine if there was an error
        has_error = "error" in result.lower() or "exception" in result.lower()

        return {
            "messages": [message],
            "execution_result": result if not has_error else None,
            "execution_error": result if has_error else None,
        }

    def _execute_code(self, code: str) -> str:
        """Execute Python code in sandbox.

        Args:
            code: Python code to execute.

        Returns:
            Execution result or error message.
        """
        self.logger.info("executing_code", code_length=len(code))

        try:
            result = execute_python.invoke({"code": code})
            self.logger.info("code_executed", result_length=len(result))
            return result
        except Exception as e:
            error_msg = f"Execution failed: {type(e).__name__}: {str(e)}"
            self.logger.error("execution_failed", error=str(e))
            return error_msg

    def _analyze_result(self, code: str, result: str) -> str:
        """Analyze execution result and provide summary.

        Args:
            code: The executed code.
            result: The execution result.

        Returns:
            Analysis summary.
        """
        # Quick analysis without LLM for simple cases
        if "Error" in result or "Exception" in result:
            return f"**Execution Failed**\n\n{result}"

        if "executed successfully with no output" in result.lower():
            return "**Execution Successful**\n\nThe code ran without producing output. This might be expected if the code only defines functions or classes without calling them."

        return f"**Execution Successful**\n\n{result}"


class CodeArtifactBuilder:
    """Helper to build code artifacts for state."""

    @staticmethod
    def create(
        code: str,
        language: str,
        description: str,
        review_status: str = "pending",
        review_comments: Optional[str] = None,
        execution_result: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a code artifact dictionary.

        Args:
            code: The code content.
            language: Programming language.
            description: Description of what the code does.
            review_status: Current review status.
            review_comments: Review comments if any.
            execution_result: Execution result if run.

        Returns:
            Code artifact dictionary.
        """
        return {
            "code": code,
            "language": language,
            "description": description,
            "review_status": review_status,
            "review_comments": review_comments,
            "execution_result": execution_result,
        }
