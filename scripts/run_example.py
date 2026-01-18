#!/usr/bin/env python3
"""Example script demonstrating the hierarchical agent system."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.graphs.main_graph import run_task, stream_task
from src.utils.logging_config import setup_logging

# Setup logging
setup_logging("INFO")


def run_research_example():
    """Run a research task example."""
    print("\n" + "=" * 60)
    print("EXAMPLE 1: Research Task")
    print("=" * 60)

    task = "Research the latest trends in AI agents and summarize the key developments"

    print(f"\nTask: {task}")
    print("-" * 60)

    result = run_task(task, max_iterations=5)

    print(f"\nStatus: {result.get('status', 'unknown')}")
    print(f"Iterations: {result.get('iteration', 0)}")

    if result.get("final_answer"):
        print("\nFinal Answer:")
        print(result["final_answer"])

    if result.get("errors"):
        print("\nErrors:")
        for error in result["errors"]:
            print(f"  - {error}")


def run_coding_example():
    """Run a coding task example."""
    print("\n" + "=" * 60)
    print("EXAMPLE 2: Coding Task")
    print("=" * 60)

    task = "Write a Python function that calculates the nth Fibonacci number efficiently using memoization"

    print(f"\nTask: {task}")
    print("-" * 60)

    result = run_task(task, max_iterations=8)

    print(f"\nStatus: {result.get('status', 'unknown')}")
    print(f"Iterations: {result.get('iteration', 0)}")

    if result.get("code_artifacts"):
        print("\nGenerated Code:")
        for artifact in result["code_artifacts"]:
            print(f"\n```{artifact.get('language', 'python')}")
            print(artifact.get("code", ""))
            print("```")

            if artifact.get("execution_result"):
                print("\nExecution Result:")
                print(artifact["execution_result"])

    if result.get("final_answer"):
        print("\nFinal Answer:")
        print(result["final_answer"])


def run_analysis_example():
    """Run an analysis task example."""
    print("\n" + "=" * 60)
    print("EXAMPLE 3: Analysis Task")
    print("=" * 60)

    task = "Analyze the time complexity of different sorting algorithms and provide a comparison"

    print(f"\nTask: {task}")
    print("-" * 60)

    result = run_task(task, max_iterations=5)

    print(f"\nStatus: {result.get('status', 'unknown')}")
    print(f"Iterations: {result.get('iteration', 0)}")

    if result.get("analysis_results"):
        print("\nAnalysis Results:")
        for i, analysis in enumerate(result["analysis_results"]):
            print(f"\n--- Analysis {i + 1} ---")
            print(analysis)

    if result.get("final_answer"):
        print("\nFinal Answer:")
        print(result["final_answer"])


def run_streaming_example():
    """Run a task with streaming output."""
    print("\n" + "=" * 60)
    print("EXAMPLE 4: Streaming Task")
    print("=" * 60)

    task = "Write a Python function that checks if a number is prime"

    print(f"\nTask: {task}")
    print("-" * 60)
    print("\nStreaming progress:")

    for state_update in stream_task(task, max_iterations=5):
        for node_name, state in state_update.items():
            iteration = state.get("iteration", 0)
            status = state.get("status", "in_progress")
            print(f"  [{node_name}] Iteration {iteration} - Status: {status}")

    print("\nStreaming complete!")


def main():
    """Run all examples."""
    print("\n🤖 Hierarchical Multi-Agent System Examples")
    print("=" * 60)

    # Menu
    print("\nSelect an example to run:")
    print("1. Research Task")
    print("2. Coding Task")
    print("3. Analysis Task")
    print("4. Streaming Task")
    print("5. Run All")
    print("0. Exit")

    choice = input("\nEnter choice (0-5): ").strip()

    if choice == "1":
        run_research_example()
    elif choice == "2":
        run_coding_example()
    elif choice == "3":
        run_analysis_example()
    elif choice == "4":
        run_streaming_example()
    elif choice == "5":
        run_research_example()
        run_coding_example()
        run_analysis_example()
        run_streaming_example()
    elif choice == "0":
        print("\nGoodbye!")
    else:
        print("\nInvalid choice. Running coding example by default...")
        run_coding_example()


if __name__ == "__main__":
    main()
