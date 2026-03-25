"""Configuration for LangSmith observability and tracing."""

import os
from typing import Dict, List
from enum import Enum


class Environment(str, Enum):
    """Deployment environment."""
    DEVELOPMENT = "dev"
    STAGING = "staging"
    PRODUCTION = "prod"


class ObservabilityConfig:
    """Configuration for LangSmith observability integration."""

    def __init__(self):
        self.api_key = os.getenv("LANGSMITH_API_KEY", "")
        self.project_name = os.getenv("LANGSMITH_PROJECT", "chicago-sports-summarizer")
        self.tracing_enabled = os.getenv("LANGSMITH_TRACING", "true").lower() in ("true", "1")
        self.environment = Environment(os.getenv("ENV", "dev"))
        
        # Sampling: reduce cost in production by sampling a percentage of runs
        self.sampling_rate = float(os.getenv("LANGSMITH_SAMPLING_RATE", "1.0"))
        
    def get_tags(self) -> List[str]:
        """Get base tags for all runs."""
        tags = [
            f"env:{self.environment.value}",
            "source:chicago-sports-summarizer"
        ]
        return tags

    def get_run_metadata(self, run_type: str) -> Dict[str, str]:
        """Get base metadata for a run."""
        return {
            "run_type": run_type,
            "environment": self.environment.value,
            "import_source": "chicago-sports-summarizer",
        }

    @property
    def is_enabled(self) -> bool:
        """Check if tracing is enabled."""
        return self.tracing_enabled and bool(self.api_key)

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.environment == Environment.PRODUCTION

    @property
    def should_trace_this_run(self) -> bool:
        """Determine if this run should be traced (based on sampling rate)."""
        if not self.is_enabled:
            return False
        
        import random
        return random.random() < self.sampling_rate


# Global config instance
config = ObservabilityConfig()
