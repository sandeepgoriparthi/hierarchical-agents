"""Configuration management for the hierarchical agent system."""

import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


@dataclass
class OllamaConfig:
    """Ollama LLM configuration."""

    base_url: str = field(
        default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    )
    model: str = field(
        default_factory=lambda: os.getenv("OLLAMA_MODEL", "phi4")
    )
    temperature: float = 0.7
    timeout: int = 120


@dataclass
class ExecutionConfig:
    """Code execution configuration."""

    max_iterations: int = field(
        default_factory=lambda: int(os.getenv("MAX_ITERATIONS", "10"))
    )
    code_timeout: int = field(
        default_factory=lambda: int(os.getenv("CODE_EXECUTION_TIMEOUT", "30"))
    )
    max_code_revisions: int = 3


@dataclass
class PersistenceConfig:
    """State persistence configuration."""

    sqlite_path: Path = field(
        default_factory=lambda: Path(os.getenv("SQLITE_DB_PATH", "./data/checkpoints.db"))
    )

    def __post_init__(self):
        """Ensure the data directory exists."""
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)


@dataclass
class LoggingConfig:
    """Logging configuration."""

    level: str = field(
        default_factory=lambda: os.getenv("LOG_LEVEL", "INFO")
    )
    format: str = "json"
    include_timestamps: bool = True


@dataclass
class Config:
    """Main configuration container."""

    ollama: OllamaConfig = field(default_factory=OllamaConfig)
    execution: ExecutionConfig = field(default_factory=ExecutionConfig)
    persistence: PersistenceConfig = field(default_factory=PersistenceConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    # Team definitions
    teams: dict = field(default_factory=lambda: {
        "research": ["researcher"],
        "coding": ["coder", "reviewer", "executor"],
        "analysis": ["analyst"],
    })


# Global configuration instance
_config: Optional[Config] = None


def get_config() -> Config:
    """Get or create the global configuration instance."""
    global _config
    if _config is None:
        _config = Config()
    return _config


def reset_config() -> None:
    """Reset the global configuration (useful for testing)."""
    global _config
    _config = None
