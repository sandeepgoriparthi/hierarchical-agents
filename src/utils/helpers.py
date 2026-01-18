"""Helper utilities for the agent system."""

import re
from typing import List, Optional

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage


def format_messages(messages: List[BaseMessage], max_length: int = 1000) -> str:
    """Format a list of messages into a readable string.

    Args:
        messages: List of LangChain messages.
        max_length: Maximum length per message content.

    Returns:
        Formatted string representation of messages.
    """
    formatted = []
    for msg in messages:
        role = "Human" if isinstance(msg, HumanMessage) else "AI"
        content = truncate_text(msg.content, max_length)
        formatted.append(f"{role}: {content}")
    return "\n".join(formatted)


def extract_code_blocks(text: str) -> List[dict]:
    """Extract code blocks from markdown-formatted text.

    Args:
        text: Text potentially containing markdown code blocks.

    Returns:
        List of dicts with 'language' and 'code' keys.
    """
    pattern = r"```(\w*)\n(.*?)```"
    matches = re.findall(pattern, text, re.DOTALL)

    return [
        {"language": lang or "text", "code": code.strip()}
        for lang, code in matches
    ]


def truncate_text(text: str, max_length: int = 500, suffix: str = "...") -> str:
    """Truncate text to a maximum length.

    Args:
        text: Text to truncate.
        max_length: Maximum allowed length.
        suffix: Suffix to append if truncated.

    Returns:
        Truncated text with suffix if needed.
    """
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def clean_code(code: str) -> str:
    """Clean code by removing markdown artifacts and extra whitespace.

    Args:
        code: Raw code string.

    Returns:
        Cleaned code string.
    """
    # Remove markdown code block markers if present
    code = re.sub(r"^```\w*\n?", "", code)
    code = re.sub(r"\n?```$", "", code)
    return code.strip()


def parse_json_from_text(text: str) -> Optional[dict]:
    """Attempt to extract and parse JSON from text.

    Args:
        text: Text potentially containing JSON.

    Returns:
        Parsed dict or None if no valid JSON found.
    """
    import json

    # Try to find JSON object in text
    json_pattern = r"\{[^{}]*\}"
    matches = re.findall(json_pattern, text)

    for match in matches:
        try:
            return json.loads(match)
        except json.JSONDecodeError:
            continue

    # Try parsing the entire text as JSON
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def create_task_summary(task: str, results: List[str]) -> str:
    """Create a summary of task completion.

    Args:
        task: Original task description.
        results: List of result strings from agents.

    Returns:
        Formatted summary string.
    """
    summary_parts = [
        f"## Task: {task}",
        "",
        "## Results:",
    ]

    for i, result in enumerate(results, 1):
        summary_parts.append(f"\n### Step {i}")
        summary_parts.append(result)

    return "\n".join(summary_parts)
