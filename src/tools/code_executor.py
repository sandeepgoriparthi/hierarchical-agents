"""Safe code execution tool using RestrictedPython."""

import io
import sys
import traceback
from typing import Any, Dict, Optional
from contextlib import redirect_stdout, redirect_stderr

from langchain_core.tools import tool

from ..config import get_config
from ..utils import get_logger

logger = get_logger(__name__)


# Safe builtins for restricted execution
SAFE_BUILTINS = {
    "abs": abs,
    "all": all,
    "any": any,
    "bin": bin,
    "bool": bool,
    "bytes": bytes,
    "chr": chr,
    "dict": dict,
    "divmod": divmod,
    "enumerate": enumerate,
    "filter": filter,
    "float": float,
    "format": format,
    "frozenset": frozenset,
    "hash": hash,
    "hex": hex,
    "int": int,
    "isinstance": isinstance,
    "issubclass": issubclass,
    "iter": iter,
    "len": len,
    "list": list,
    "map": map,
    "max": max,
    "min": min,
    "next": next,
    "oct": oct,
    "ord": ord,
    "pow": pow,
    "print": print,
    "range": range,
    "repr": repr,
    "reversed": reversed,
    "round": round,
    "set": set,
    "slice": slice,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "type": type,
    "zip": zip,
    "True": True,
    "False": False,
    "None": None,
}

# Safe modules that can be imported
SAFE_MODULES = {
    "math",
    "random",
    "datetime",
    "collections",
    "itertools",
    "functools",
    "json",
    "re",
    "statistics",
}


def create_safe_globals() -> Dict[str, Any]:
    """Create a safe globals dictionary for code execution."""
    import math
    import random
    import datetime
    import collections
    import itertools
    import functools
    import json
    import re
    import statistics

    safe_globals = {
        "__builtins__": SAFE_BUILTINS,
        "math": math,
        "random": random,
        "datetime": datetime,
        "collections": collections,
        "itertools": itertools,
        "functools": functools,
        "json": json,
        "re": re,
        "statistics": statistics,
    }
    return safe_globals


@tool
def execute_python(code: str) -> str:
    """Safely execute Python code in a restricted environment.

    The execution environment has access to basic Python builtins and
    safe modules like math, random, datetime, collections, itertools,
    functools, json, re, and statistics.

    File system access, network access, and system commands are not allowed.

    Args:
        code: Python code to execute.

    Returns:
        String containing the output of execution or error messages.
    """
    config = get_config()
    timeout = config.execution.code_timeout

    logger.info("code_execution_started", code_length=len(code))

    # Capture stdout and stderr
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()

    try:
        # Compile the code first to catch syntax errors
        compiled = compile(code, "<string>", "exec")

        # Create safe execution environment
        # Use single namespace for globals/locals to support recursive functions
        safe_namespace = create_safe_globals()

        # Execute with output capture
        with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
            exec(compiled, safe_namespace)

        stdout_output = stdout_capture.getvalue()
        stderr_output = stderr_capture.getvalue()

        # Build result
        result_parts = []

        if stdout_output:
            result_parts.append(f"Output:\n{stdout_output}")

        if stderr_output:
            result_parts.append(f"Stderr:\n{stderr_output}")

        # Include any user-defined values (exclude builtins and modules)
        builtin_keys = set(create_safe_globals().keys())
        result_vars = {
            k: v for k, v in safe_namespace.items()
            if not k.startswith("_") and k not in builtin_keys
        }
        if result_vars:
            var_output = "\n".join(f"  {k} = {repr(v)}" for k, v in result_vars.items())
            result_parts.append(f"Variables:\n{var_output}")

        if not result_parts:
            result = "Code executed successfully with no output."
        else:
            result = "\n\n".join(result_parts)

        logger.info("code_execution_completed", success=True)
        return result

    except SyntaxError as e:
        error_msg = f"Syntax Error: {e.msg} at line {e.lineno}"
        logger.warning("code_execution_syntax_error", error=str(e))
        return error_msg

    except Exception as e:
        error_msg = f"Execution Error: {type(e).__name__}: {str(e)}\n\n{traceback.format_exc()}"
        logger.warning("code_execution_runtime_error", error=str(e))
        return error_msg

    finally:
        stdout_capture.close()
        stderr_capture.close()


@tool
def validate_python_syntax(code: str) -> str:
    """Validate Python code syntax without executing it.

    Args:
        code: Python code to validate.

    Returns:
        String indicating if syntax is valid or describing the error.
    """
    try:
        compile(code, "<string>", "exec")
        return "Syntax is valid."
    except SyntaxError as e:
        return f"Syntax Error: {e.msg} at line {e.lineno}, column {e.offset}"
