"""Prompt templates for agents."""

from .supervisor_prompts import SUPERVISOR_SYSTEM_PROMPT, SUPERVISOR_ROUTING_PROMPT
from .researcher_prompts import RESEARCHER_SYSTEM_PROMPT
from .coder_prompts import CODER_SYSTEM_PROMPT
from .reviewer_prompts import REVIEWER_SYSTEM_PROMPT

__all__ = [
    "SUPERVISOR_SYSTEM_PROMPT",
    "SUPERVISOR_ROUTING_PROMPT",
    "RESEARCHER_SYSTEM_PROMPT",
    "CODER_SYSTEM_PROMPT",
    "REVIEWER_SYSTEM_PROMPT",
]
