"""Streamlit UI for the Hierarchical Multi-Agent Task Solver."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
from datetime import datetime

from src.graphs.main_graph import run_task, stream_task
from src.utils.logging_config import setup_logging


# Initialize logging
setup_logging()

# Page configuration
st.set_page_config(
    page_title="Hierarchical Multi-Agent Solver",
    page_icon="🤖",
    layout="wide",
)


def init_session_state():
    """Initialize session state variables."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "task_history" not in st.session_state:
        st.session_state.task_history = []
    if "current_task" not in st.session_state:
        st.session_state.current_task = None
    if "show_details" not in st.session_state:
        st.session_state.show_details = False


def display_header():
    """Display the app header."""
    st.title("🤖 Hierarchical Multi-Agent Task Solver")
    st.markdown("""
    This system uses multiple AI agents organized in a hierarchy to solve complex tasks:
    - **Supervisor**: Routes tasks and synthesizes results
    - **Research Team**: Gathers information from the web
    - **Coding Team**: Writes, reviews, and executes code
    - **Analysis Team**: Performs data analysis and calculations
    """)


def display_sidebar():
    """Display the sidebar with settings and history."""
    with st.sidebar:
        st.header("⚙️ Settings")

        max_iterations = st.slider(
            "Max Iterations",
            min_value=1,
            max_value=20,
            value=10,
            help="Maximum number of agent iterations",
        )

        use_streaming = st.checkbox(
            "Stream Results",
            value=True,
            help="Show results as they're generated",
        )

        st.session_state.show_details = st.checkbox(
            "Show Details",
            value=st.session_state.show_details,
            help="Show detailed agent interactions",
        )

        st.divider()

        st.header("📜 Task History")
        for i, task in enumerate(st.session_state.task_history[-5:]):
            with st.expander(f"Task {i + 1}: {task['task'][:30]}..."):
                st.write(f"**Status**: {task['status']}")
                st.write(f"**Time**: {task['timestamp']}")
                if task.get('final_answer'):
                    st.write(f"**Result**: {task['final_answer'][:200]}...")

        if st.button("Clear History"):
            st.session_state.task_history = []
            st.session_state.messages = []
            st.rerun()

        return max_iterations, use_streaming


def display_example_tasks():
    """Display example task buttons."""
    st.subheader("📝 Example Tasks")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("🔍 Research AI Trends", use_container_width=True):
            return "Research the latest trends in AI agents and provide a summary"

        if st.button("💻 Fibonacci Function", use_container_width=True):
            return "Write a Python function to calculate fibonacci numbers efficiently"

    with col2:
        if st.button("📊 Sorting Analysis", use_container_width=True):
            return "Analyze and compare the performance of different sorting algorithms"

        if st.button("🧮 Prime Calculator", use_container_width=True):
            return "Write a Python function that checks if a number is prime and finds all primes up to N"

    return None


def display_results(result: dict):
    """Display task results."""
    st.subheader("📋 Results")

    # Status
    status = result.get("status", "unknown")
    if status == "completed":
        st.success(f"✅ Task Completed (Iterations: {result.get('iteration', 0)})")
    elif status == "failed":
        st.error("❌ Task Failed")
    else:
        st.warning(f"⚠️ Status: {status}")

    # Final answer
    if result.get("final_answer"):
        st.markdown("### Final Answer")
        st.markdown(result["final_answer"])

    # Errors
    if result.get("errors"):
        st.markdown("### Errors")
        for error in result["errors"]:
            st.error(error)

    # Details
    if st.session_state.show_details:
        with st.expander("🔍 Detailed Results"):
            # Research results
            if result.get("research_results"):
                st.markdown("#### Research Results")
                for i, res in enumerate(result["research_results"]):
                    st.markdown(f"**Finding {i + 1}:**")
                    st.markdown(res)

            # Code artifacts
            if result.get("code_artifacts"):
                st.markdown("#### Code Artifacts")
                for i, artifact in enumerate(result["code_artifacts"]):
                    st.markdown(f"**Code {i + 1}:** ({artifact.get('language', 'unknown')})")
                    st.code(artifact.get("code", ""), language=artifact.get("language", "python"))
                    if artifact.get("execution_result"):
                        st.markdown("**Execution Result:**")
                        st.text(artifact["execution_result"])

            # Analysis results
            if result.get("analysis_results"):
                st.markdown("#### Analysis Results")
                for i, res in enumerate(result["analysis_results"]):
                    st.markdown(f"**Analysis {i + 1}:**")
                    st.markdown(res)


def run_with_streaming(task: str, max_iterations: int):
    """Run task with streaming updates."""
    progress_container = st.container()
    result_container = st.container()

    with progress_container:
        progress_bar = st.progress(0)
        status_text = st.empty()

    final_result = None
    iteration = 0

    for state_update in stream_task(task, max_iterations):
        # Get the node name and state
        for node_name, state in state_update.items():
            iteration = state.get("iteration", iteration)
            progress = min(iteration / max_iterations, 1.0)
            progress_bar.progress(progress)

            status_text.text(f"🔄 Processing: {node_name} (Iteration {iteration}/{max_iterations})")

            final_result = state

    progress_bar.progress(1.0)
    status_text.text("✅ Complete!")

    return final_result


def main():
    """Main application function."""
    init_session_state()
    display_header()

    max_iterations, use_streaming = display_sidebar()

    # Example tasks
    example_task = display_example_tasks()

    st.divider()

    # Task input
    st.subheader("🎯 Enter Your Task")
    task_input = st.text_area(
        "Describe what you want the agents to accomplish:",
        value=example_task or "",
        height=100,
        placeholder="E.g., 'Research the latest developments in quantum computing and summarize the key findings'",
    )

    col1, col2 = st.columns([1, 4])
    with col1:
        run_button = st.button("🚀 Run Task", type="primary", use_container_width=True)

    if run_button and task_input:
        st.session_state.current_task = task_input

        with st.spinner("🤖 Agents working on your task..."):
            try:
                if use_streaming:
                    result = run_with_streaming(task_input, max_iterations)
                else:
                    result = run_task(task_input, max_iterations)

                # Save to history
                st.session_state.task_history.append({
                    "task": task_input,
                    "status": result.get("status", "unknown"),
                    "final_answer": result.get("final_answer", ""),
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                })

                # Display results
                display_results(result)

            except Exception as e:
                st.error(f"Error running task: {str(e)}")
                st.exception(e)

    elif run_button:
        st.warning("Please enter a task description.")

    # Footer
    st.divider()
    st.markdown("""
    ---
    **Hierarchical Multi-Agent Task Solver** | Built with LangGraph and Ollama

    The system uses a supervisor-worker pattern where:
    1. The Supervisor analyzes your task and routes it to the appropriate team
    2. Teams complete their specialized work and report back
    3. The Supervisor synthesizes all results into a final answer
    """)


if __name__ == "__main__":
    main()
