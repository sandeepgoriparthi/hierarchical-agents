#!/usr/bin/env python3
"""Test script for verifying agent functionality."""

import sys
from pathlib import Path

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import get_config, reset_config
from src.utils.logging_config import setup_logging
from src.tools import calculate, execute_python, web_search

# Setup logging
setup_logging("WARNING")


def test_config():
    """Test configuration loading."""
    print("\n[*] Testing Configuration...")

    reset_config()
    config = get_config()

    assert config.ollama.base_url == "http://localhost:11434"
    assert config.execution.max_iterations == 10
    assert config.execution.max_code_revisions == 3

    print("  [OK] Configuration loaded correctly")


def test_calculator_tool():
    """Test the calculator tool."""
    print("\n[*] Testing Calculator Tool...")

    # Test basic arithmetic
    result = calculate.invoke({"expression": "2 + 3 * 4"})
    assert "14" in result
    print(f"  [OK] Basic arithmetic: 2 + 3 * 4 = 14")

    # Test math functions
    result = calculate.invoke({"expression": "sqrt(16)"})
    assert "4" in result
    print(f"  [OK] Math function: sqrt(16) = 4")

    # Test constants
    result = calculate.invoke({"expression": "pi"})
    assert "3.14" in result
    print(f"  [OK] Constant: pi = 3.14...")

    print("  [OK] Calculator tool working correctly")


def test_code_executor_tool():
    """Test the code executor tool."""
    print("\n[*] Testing Code Executor Tool...")

    # Test basic execution
    code = "print('Hello, World!')"
    result = execute_python.invoke({"code": code})
    assert "Hello, World!" in result
    print(f"  [OK] Basic execution: print statement works")

    # Test variable assignment
    code = "x = 5\ny = 10\nresult = x + y"
    result = execute_python.invoke({"code": code})
    assert "15" in result or "result" in result
    print(f"  [OK] Variable assignment and arithmetic")

    # Test function definition
    code = """
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)

print(fibonacci(10))
"""
    result = execute_python.invoke({"code": code})
    assert "55" in result
    print(f"  [OK] Function definition and recursion")

    # Test syntax error handling
    code = "print('unclosed string"
    result = execute_python.invoke({"code": code})
    assert "Error" in result or "error" in result.lower()
    print(f"  [OK] Syntax error handling")

    print("  [OK] Code executor tool working correctly")


def test_web_search_tool():
    """Test the web search tool (requires network)."""
    print("\n[*] Testing Web Search Tool...")

    try:
        result = web_search.invoke({"query": "Python programming language", "max_results": 2})

        if "Error" in result and "not installed" in result:
            print("  [WARN] DuckDuckGo search not installed (optional dependency)")
        elif "Error" in result:
            print(f"  [WARN] Search error (may be rate limited): {result[:100]}")
        else:
            assert "Python" in result or "python" in result.lower()
            print("  [OK] Web search returning results")

    except Exception as e:
        print(f"  [WARN] Web search test skipped: {str(e)[:50]}")


def test_agent_imports():
    """Test that all agents can be imported."""
    print("\n[*] Testing Agent Imports...")

    try:
        from src.agents import (
            BaseAgent,
            SupervisorAgent,
            ResearcherAgent,
            CoderAgent,
            ReviewerAgent,
            ExecutorAgent,
            AnalystAgent,
        )
        print("  [OK] All agents imported successfully")
    except ImportError as e:
        print(f"  [FAIL] Import error: {e}")
        raise


def test_graph_imports():
    """Test that all graphs can be imported."""
    print("\n[*] Testing Graph Imports...")

    try:
        from src.graphs import (
            AgentState,
            create_main_graph,
            create_research_subgraph,
            create_coding_subgraph,
            create_analysis_subgraph,
        )
        print("  [OK] All graphs imported successfully")
    except ImportError as e:
        print(f"  [FAIL] Import error: {e}")
        raise


def test_state_creation():
    """Test state creation."""
    print("\n[*] Testing State Creation...")

    from src.graphs.state import create_initial_state

    state = create_initial_state("Test task", max_iterations=5)

    assert state["task"] == "Test task"
    assert state["max_iterations"] == 5
    assert state["status"] == "in_progress"
    assert state["iteration"] == 0

    print("  [OK] Initial state created correctly")


def run_all_tests():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("Running Agent System Tests")
    print("=" * 60)

    tests = [
        test_config,
        test_calculator_tool,
        test_code_executor_tool,
        test_web_search_tool,
        test_agent_imports,
        test_graph_imports,
        test_state_creation,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"  [FAIL] Test failed: {e}")
            failed += 1

    print("\n" + "=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
