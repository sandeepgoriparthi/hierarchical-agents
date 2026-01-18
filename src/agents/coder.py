"""Coder agent for code generation."""

from typing import Any, Dict, Optional

from langchain_core.messages import AIMessage

from .base import BaseAgent
from ..prompts.coder_prompts import (
    CODER_SYSTEM_PROMPT,
    CODER_TASK_PROMPT,
    CODER_REVISION_PROMPT,
)
from ..utils import get_logger, extract_code_blocks

logger = get_logger(__name__)


class CoderAgent(BaseAgent):
    """Coder agent specialized in generating code.

    Generates code based on requirements and can revise based on
    review feedback.
    """

    def __init__(self, model: Optional[str] = None, temperature: float = 0.4):
        """Initialize the coder agent.

        Args:
            model: Optional model override.
            temperature: LLM temperature.
        """
        super().__init__(
            name="coder",
            system_prompt=CODER_SYSTEM_PROMPT,
            tools=None,  # Coder generates code as output, doesn't use tools
            model=model,
            temperature=temperature,
        )

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process a coding task.

        Args:
            state: Current graph state.

        Returns:
            State updates with generated code.
        """
        requirement = state.get("requirement", state.get("task", ""))
        language = state.get("language", "python")
        existing_code = state.get("code")
        review_comments = state.get("review_comments")

        self.logger.info(
            "coder_processing",
            requirement=requirement[:100],
            has_existing_code=bool(existing_code),
        )

        if existing_code and review_comments:
            # This is a revision
            code = self._revise_code(existing_code, review_comments, language)
        else:
            # New code generation
            code = self._generate_code(requirement, language, state)

        message = AIMessage(content=f"Generated code:\n\n```{language}\n{code}\n```")

        return {
            "messages": [message],
            "code": code,
            "language": language,
            "review_status": "pending",
        }

    def _generate_code(
        self,
        requirement: str,
        language: str,
        state: Dict[str, Any],
    ) -> str:
        """Generate new code based on requirements.

        Args:
            requirement: Code requirement description.
            language: Target programming language.
            state: Current graph state for context.

        Returns:
            Generated code string.
        """
        context = self._build_context(state)

        prompt = CODER_TASK_PROMPT.format(
            requirement=requirement,
            context=context,
            language=language,
        )

        response = self.invoke(prompt)
        code = self._extract_code(response.content, language)

        self.logger.info("code_generated", language=language, code_length=len(code))

        return code

    def _revise_code(
        self,
        code: str,
        feedback: str,
        language: str,
    ) -> str:
        """Revise code based on review feedback.

        Args:
            code: Original code to revise.
            feedback: Review feedback to address.
            language: Programming language.

        Returns:
            Revised code string.
        """
        prompt = CODER_REVISION_PROMPT.format(
            language=language,
            code=code,
            feedback=feedback,
        )

        response = self.invoke(prompt)
        revised_code = self._extract_code(response.content, language)

        self.logger.info(
            "code_revised",
            language=language,
            original_length=len(code),
            revised_length=len(revised_code),
        )

        return revised_code

    def _build_context(self, state: Dict[str, Any]) -> str:
        """Build context for code generation.

        Args:
            state: Current graph state.

        Returns:
            Context string.
        """
        context_parts = []

        if state.get("research_results"):
            context_parts.append(
                "Research findings:\n" + "\n".join(state["research_results"][-2:])
            )

        if state.get("analysis_results"):
            context_parts.append(
                "Analysis insights:\n" + "\n".join(state["analysis_results"][-2:])
            )

        return "\n\n".join(context_parts) if context_parts else "No prior context."

    def _extract_code(self, text: str, expected_language: str) -> str:
        """Extract code from LLM response.

        Args:
            text: Raw LLM response.
            expected_language: Expected programming language.

        Returns:
            Extracted code string.
        """
        # Try to extract code blocks
        code_blocks = extract_code_blocks(text)

        if code_blocks:
            # Prefer blocks matching the expected language
            for block in code_blocks:
                if block["language"].lower() == expected_language.lower():
                    return block["code"]
            # Fall back to first code block
            return code_blocks[0]["code"]

        # If no code blocks found, try to find code-like content
        lines = text.split("\n")
        code_lines = []
        in_code = False

        for line in lines:
            # Heuristics for detecting code
            if any(
                line.strip().startswith(kw)
                for kw in ["def ", "class ", "import ", "from ", "if ", "for ", "while "]
            ):
                in_code = True

            if in_code or line.startswith("    ") or line.startswith("\t"):
                code_lines.append(line)
                in_code = True
            elif in_code and line.strip() == "":
                code_lines.append(line)

        if code_lines:
            return "\n".join(code_lines).strip()

        # Last resort: return the whole text
        return text.strip()
