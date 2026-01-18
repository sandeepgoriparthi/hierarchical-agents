# Hierarchical Multi-Agent Task Solver

A production-ready hierarchical multi-agent system built with LangGraph that demonstrates supervisor-worker patterns, task decomposition, and autonomous problem solving.

## Architecture

```
                           ┌─────────────────────┐
                           │     User Input      │
                           └──────────┬──────────┘
                                      │
                           ┌──────────▼──────────┐
                           │     SUPERVISOR      │
                           │  (Task Router &     │
                           │   Synthesizer)      │
                           └──────────┬──────────┘
                                      │
            ┌─────────────────────────┼─────────────────────────┐
            │                         │                         │
   ┌────────▼────────┐     ┌─────────▼─────────┐     ┌────────▼────────┐
   │  RESEARCH TEAM  │     │   CODING TEAM     │     │  ANALYSIS TEAM  │
   │    Subgraph     │     │    Subgraph       │     │    Subgraph     │
   └────────┬────────┘     └─────────┬─────────┘     └────────┬────────┘
            │                        │                        │
   ┌────────┴────────┐     ┌────────┴────────┐      ┌────────┴────────┐
   │   Researcher    │     │     Coder       │      │    Analyst      │
   │   (Web Search)  │     │  (Code Gen)     │      │  (Data Analysis)│
   └─────────────────┘     └────────┬────────┘      └─────────────────┘
                           ┌────────┴────────┐
                           │    Reviewer     │
                           │  (Code Review)  │
                           └────────┬────────┘
                           ┌────────┴────────┐
                           │    Executor     │
                           │  (Run & Test)   │
                           └─────────────────┘
```

## Features

- **Hierarchical Agent Structure**: Supervisor agent orchestrates specialized teams
- **Task Decomposition**: Complex tasks are broken down and routed to appropriate teams
- **Code Review Loop**: Generated code goes through review cycles before execution
- **Safe Code Execution**: Sandboxed Python execution environment
- **Web Search Integration**: Research capability via DuckDuckGo
- **State Persistence**: Optional SQLite-based checkpointing
- **Streamlit UI**: Interactive web interface for task submission

## Installation

### Prerequisites

- Python 3.10+
- [Ollama](https://ollama.ai/) with a compatible model (phi4 or llama3)

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd hierarchical-agents
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment:
```bash
cp .env.example .env
# Edit .env with your settings
```

5. Ensure Ollama is running with your chosen model:
```bash
ollama pull phi4
ollama serve
```

## Usage

### Command Line

Run the example script:
```bash
python scripts/run_example.py
```

### Streamlit UI

Launch the web interface:
```bash
streamlit run app/streamlit_app.py
```

### Programmatic Usage

```python
from src.graphs.main_graph import run_task

# Simple task execution
result = run_task(
    "Write a Python function to calculate fibonacci numbers",
    max_iterations=10
)

print(result["final_answer"])
```

### Streaming Results

```python
from src.graphs.main_graph import stream_task

for state_update in stream_task("Research AI trends", max_iterations=5):
    for node_name, state in state_update.items():
        print(f"[{node_name}] Status: {state.get('status')}")
```

## Project Structure

```
hierarchical-agents/
├── requirements.txt          # Python dependencies
├── .env.example              # Environment configuration template
├── .gitignore
├── README.md
│
├── src/
│   ├── __init__.py
│   ├── config.py             # Configuration management
│   │
│   ├── agents/               # Agent implementations
│   │   ├── base.py           # Base agent class
│   │   ├── supervisor.py     # Main supervisor
│   │   ├── researcher.py     # Research specialist
│   │   ├── coder.py          # Code generation
│   │   ├── reviewer.py       # Code review
│   │   ├── executor.py       # Code execution
│   │   └── analyst.py        # Data analysis
│   │
│   ├── tools/                # Tool implementations
│   │   ├── web_search.py     # DuckDuckGo search
│   │   ├── code_executor.py  # Safe Python execution
│   │   ├── calculator.py     # Math operations
│   │   └── file_operations.py # Sandboxed file I/O
│   │
│   ├── graphs/               # LangGraph definitions
│   │   ├── state.py          # State schemas
│   │   ├── main_graph.py     # Main orchestration
│   │   ├── research_subgraph.py
│   │   ├── coding_subgraph.py
│   │   └── analysis_subgraph.py
│   │
│   ├── prompts/              # Agent prompts
│   │   ├── supervisor_prompts.py
│   │   ├── researcher_prompts.py
│   │   ├── coder_prompts.py
│   │   └── reviewer_prompts.py
│   │
│   └── utils/                # Utilities
│       ├── logging_config.py
│       └── helpers.py
│
├── app/
│   └── streamlit_app.py      # Web UI
│
├── scripts/
│   ├── run_example.py        # Example usage
│   └── test_agents.py        # Quick test script
│
└── tests/                    # Test suite
    ├── test_supervisor.py
    ├── test_tools.py
    └── test_graphs.py
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OLLAMA_BASE_URL` | Ollama API endpoint | `http://localhost:11434` |
| `OLLAMA_MODEL` | Model to use | `phi4` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `MAX_ITERATIONS` | Max agent iterations | `10` |
| `CODE_EXECUTION_TIMEOUT` | Code execution timeout (seconds) | `30` |
| `SQLITE_DB_PATH` | State persistence path | `./data/checkpoints.db` |

## Agent Teams

### Supervisor
- Routes tasks to appropriate teams
- Synthesizes final results
- Monitors progress and handles failures

### Research Team
- **Researcher**: Web search and information gathering
- **Summarizer**: Synthesizes research findings

### Coding Team
- **Coder**: Generates code from requirements
- **Reviewer**: Reviews code quality and correctness
- **Executor**: Safely executes approved code

### Analysis Team
- **Analyst**: Performs calculations and data analysis

## Example Tasks

1. **Research**: "Research the latest trends in AI agents and summarize"
2. **Coding**: "Write a Python function to calculate fibonacci numbers"
3. **Analysis**: "Analyze the performance of sorting algorithms"
4. **Multi-step**: "Create a web scraper for news headlines"

## Testing

Run the test suite:
```bash
pytest tests/ -v
```

Quick verification:
```bash
python scripts/test_agents.py
```

## Security Considerations

- Code execution is sandboxed with limited builtins
- File operations are restricted to a workspace directory
- No network access from executed code
- Configurable execution timeouts

## Tech Stack

| Component | Technology |
|-----------|------------|
| Framework | LangGraph |
| LLM | Ollama (phi4/llama3) |
| State Persistence | SQLite |
| Web Search | DuckDuckGo |
| Code Execution | RestrictedPython |
| Frontend | Streamlit |
| Logging | structlog |

## License

MIT License

## Contributing

Contributions are welcome! Please read the contributing guidelines before submitting pull requests.
