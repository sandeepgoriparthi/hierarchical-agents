"""File operation tools with safety restrictions."""

import os
from pathlib import Path
from typing import Optional

from langchain_core.tools import tool

from ..utils import get_logger

logger = get_logger(__name__)

# Define a safe working directory (sandbox)
SANDBOX_DIR = Path("./workspace").resolve()


def ensure_sandbox():
    """Ensure the sandbox directory exists."""
    SANDBOX_DIR.mkdir(parents=True, exist_ok=True)


def validate_path(filepath: str) -> Path:
    """Validate and resolve a file path within the sandbox.

    Args:
        filepath: The file path to validate.

    Returns:
        Resolved Path object within the sandbox.

    Raises:
        ValueError: If the path is outside the sandbox.
    """
    ensure_sandbox()

    # Resolve the path
    if os.path.isabs(filepath):
        resolved = Path(filepath).resolve()
    else:
        resolved = (SANDBOX_DIR / filepath).resolve()

    # Check if it's within the sandbox
    try:
        resolved.relative_to(SANDBOX_DIR)
    except ValueError:
        raise ValueError(
            f"Access denied: Path '{filepath}' is outside the allowed directory"
        )

    return resolved


@tool
def read_file(filepath: str) -> str:
    """Read the contents of a file from the workspace.

    Files can only be read from within the ./workspace directory
    for security reasons.

    Args:
        filepath: Path to the file (relative to workspace or absolute).

    Returns:
        String containing file contents or error message.
    """
    logger.info("read_file_started", filepath=filepath)

    try:
        resolved_path = validate_path(filepath)

        if not resolved_path.exists():
            return f"Error: File '{filepath}' does not exist"

        if not resolved_path.is_file():
            return f"Error: '{filepath}' is not a file"

        content = resolved_path.read_text(encoding="utf-8")
        logger.info("read_file_completed", filepath=filepath, size=len(content))
        return content

    except ValueError as e:
        logger.warning("read_file_access_denied", filepath=filepath, error=str(e))
        return str(e)

    except Exception as e:
        logger.error("read_file_failed", filepath=filepath, error=str(e))
        return f"Error reading file: {str(e)}"


@tool
def write_file(filepath: str, content: str) -> str:
    """Write content to a file in the workspace.

    Files can only be written within the ./workspace directory
    for security reasons.

    Args:
        filepath: Path to the file (relative to workspace or absolute).
        content: Content to write to the file.

    Returns:
        String indicating success or error message.
    """
    logger.info("write_file_started", filepath=filepath, content_length=len(content))

    try:
        resolved_path = validate_path(filepath)

        # Create parent directories if needed
        resolved_path.parent.mkdir(parents=True, exist_ok=True)

        resolved_path.write_text(content, encoding="utf-8")
        logger.info("write_file_completed", filepath=filepath)
        return f"Successfully wrote {len(content)} characters to '{filepath}'"

    except ValueError as e:
        logger.warning("write_file_access_denied", filepath=filepath, error=str(e))
        return str(e)

    except Exception as e:
        logger.error("write_file_failed", filepath=filepath, error=str(e))
        return f"Error writing file: {str(e)}"


@tool
def list_files(directory: str = ".") -> str:
    """List files and directories in the workspace.

    Args:
        directory: Directory path relative to workspace (default: workspace root).

    Returns:
        String listing files and directories or error message.
    """
    logger.info("list_files_started", directory=directory)

    try:
        resolved_path = validate_path(directory)

        if not resolved_path.exists():
            return f"Error: Directory '{directory}' does not exist"

        if not resolved_path.is_dir():
            return f"Error: '{directory}' is not a directory"

        items = []
        for item in sorted(resolved_path.iterdir()):
            item_type = "DIR" if item.is_dir() else "FILE"
            relative_path = item.relative_to(SANDBOX_DIR)
            items.append(f"  [{item_type}] {relative_path}")

        if not items:
            return f"Directory '{directory}' is empty"

        output = f"Contents of '{directory}':\n" + "\n".join(items)
        logger.info("list_files_completed", directory=directory, count=len(items))
        return output

    except ValueError as e:
        logger.warning("list_files_access_denied", directory=directory, error=str(e))
        return str(e)

    except Exception as e:
        logger.error("list_files_failed", directory=directory, error=str(e))
        return f"Error listing directory: {str(e)}"


@tool
def delete_file(filepath: str) -> str:
    """Delete a file from the workspace.

    Args:
        filepath: Path to the file to delete.

    Returns:
        String indicating success or error message.
    """
    logger.info("delete_file_started", filepath=filepath)

    try:
        resolved_path = validate_path(filepath)

        if not resolved_path.exists():
            return f"Error: File '{filepath}' does not exist"

        if not resolved_path.is_file():
            return f"Error: '{filepath}' is not a file"

        resolved_path.unlink()
        logger.info("delete_file_completed", filepath=filepath)
        return f"Successfully deleted '{filepath}'"

    except ValueError as e:
        logger.warning("delete_file_access_denied", filepath=filepath, error=str(e))
        return str(e)

    except Exception as e:
        logger.error("delete_file_failed", filepath=filepath, error=str(e))
        return f"Error deleting file: {str(e)}"
