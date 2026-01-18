"""Reviewer agent for code review."""

from typing import Any, Dict, Literal, Optional

from langchain_core.messages import AIMessage

from .base import BaseAgent
from ..prompts.reviewer_prompts import (
    REVIEWER_SYSTEM_PROMPT,
    REVIEWER_TASK_PROMPT,
    REVIEWER_FINAL_PROMPT,
)
from ..config import get_config
from ..utils import get_logger

logger = get_logger(__name__)


class ReviewerAgent(BaseAgent):
    """Reviewer agent specialized in code review.

    Reviews code for correctness, quality, and best practices.
    Provides feedback for revisions or approves code for execution.
    """

    def __init__(self, model: Optional[str] = None, temperature: float = 0.3):
        """Initialize the reviewer agent.

        Args:
            model: Optional model override.
            temperature: LLM temperature (lower for more consistent reviews).
        """
        super().__init__(
            name="reviewer",
            system_prompt=REVIEWER_SYSTEM_PROMPT,
            tools=None,
            model=model,
            temperature=temperature,
        )
        config = get_config()
        self.max_revisions = config.execution.max_code_revisions

    def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process a code review task.

        Args:
            state: Current graph state.

        Returns:
            State updates with review results.
        """
        code = state.get("code", "")
        requirement = state.get("requirement", state.get("task", ""))
        language = state.get("language", "python")
        revision_count = state.get("revision_count", 0)
        previous_comments = state.get("review_comments", "None")

        self.logger.info(
            "reviewer_processing",
            code_length=len(code),
            revision_count=revision_count,
        )

        if revision_count >= self.max_revisions:
            # Final review after max revisions
            return self._final_review(state)

        # Perform review
        review_result = self._review_code(
            code=code,
            requirement=requirement,
            language=language,
            previous_comments=previous_comments,
            revision_number=revision_count + 1,
        )

        verdict = review_result["verdict"]
        comments = review_result["comments"]

        message = AIMessage(
            content=f"Code Review ({verdict}):\n\n{comments}"
        )

        return {
            "messages": [message],
            "review_status": verdict.lower().replace(" ", "_"),
            "review_comments": comments,
        }

    def _review_code(
        self,
        code: str,
        requirement: str,
        language: str,
        previous_comments: str,
        revision_number: int,
    ) -> Dict[str, str]:
        """Perform code review.

        Args:
            code: Code to review.
            requirement: Original requirement.
            language: Programming language.
            previous_comments: Previous review comments.
            revision_number: Current revision number.

        Returns:
            Dict with 'verdict' and 'comments'.
        """
        prompt = REVIEWER_TASK_PROMPT.format(
            requirement=requirement,
            language=language,
            code=code,
            previous_comments=previous_comments,
            revision_number=revision_number,
        )

        response = self.invoke(prompt)
        review_text = response.content

        # Parse verdict from response
        verdict = self._parse_verdict(review_text)

        self.logger.info(
            "review_completed",
            verdict=verdict,
            review_length=len(review_text),
        )

        return {
            "verdict": verdict,
            "comments": review_text,
        }

    def _final_review(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Perform final review after max revisions.

        Args:
            state: Current graph state.

        Returns:
            State updates with final verdict.
        """
        code = state.get("code", "")
        requirement = state.get("requirement", state.get("task", ""))
        language = state.get("language", "python")
        revision_count = state.get("revision_count", 0)

        # Build review history
        review_history = state.get("review_comments", "No prior reviews.")

        prompt = REVIEWER_FINAL_PROMPT.format(
            revision_count=revision_count,
            requirement=requirement,
            language=language,
            code=code,
            review_history=review_history,
        )

        response = self.invoke(prompt)
        review_text = response.content

        # For final review, be more lenient - approve if not explicitly rejected
        if "REJECTED" in review_text.upper():
            verdict = "needs_revision"  # Will trigger end due to max revisions
        else:
            verdict = "approved"

        message = AIMessage(
            content=f"Final Review ({verdict}):\n\n{review_text}"
        )

        self.logger.info(
            "final_review_completed",
            verdict=verdict,
            revision_count=revision_count,
        )

        return {
            "messages": [message],
            "review_status": verdict,
            "review_comments": review_text,
        }

    def _parse_verdict(self, review_text: str) -> Literal["approved", "needs_revision"]:
        """Parse the verdict from review text.

        Args:
            review_text: Raw review text.

        Returns:
            Verdict string.
        """
        upper_text = review_text.upper()

        if "APPROVED" in upper_text:
            return "approved"
        elif "NEEDS_REVISION" in upper_text or "NEEDS REVISION" in upper_text:
            return "needs_revision"
        else:
            # Default to needs revision if unclear
            return "needs_revision"
