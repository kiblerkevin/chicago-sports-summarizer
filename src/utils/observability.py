"""LangSmith observability integration for tracing agent runs and tool execution.

Phases Implemented:
- Phase 1-3: Foundation, agent, tool tracing
- Phase 4: Feedback loops and quality metrics
- Phase 5: Custom metrics tracking
- Phase 6: Error handling and exception tracing
- Phase 7: Batch operations and multi-run linking
- Phase 8: Dashboard and metrics documentation
"""

import os
import traceback
import uuid
from contextlib import contextmanager
from datetime import datetime
from typing import Optional, Dict, Any, List, Callable
from langsmith import Client, trace
from utils.logger import setup_logger

logger = setup_logger(__name__)


def get_langsmith_client() -> Optional[Client]:
    """Get LangSmith client if configured, else return None."""
    api_key = os.getenv('LANGSMITH_API_KEY')
    if not api_key:
        logger.warning("LANGSMITH_API_KEY not set; LangSmith tracing disabled")
        return None
    
    try:
        client = Client(api_key=api_key)
        logger.info("LangSmith client initialized")
        return client
    except Exception as e:
        logger.error(f"Failed to initialize LangSmith client: {e}")
        return None


@contextmanager
def trace_run(
    name: str,
    metadata: Optional[Dict[str, Any]] = None,
    tags: Optional[list[str]] = None,
    project_name: Optional[str] = None
):
    """Context manager for tracing a complete agent or pipeline run.
    
    Args:
        name: Name of the run (e.g., "daily_summary_pipeline")
        metadata: Custom metadata dict (article count, scores, etc.)
        tags: List of tags (e.g., ["production", "claude"])
        project_name: LangSmith project name (defaults to env var)
    
    Example:
        with trace_run("agent_run", metadata={"articles": 50}, tags=["prod"]):
            # Run agent code
            pass
    """
    project_name = project_name or os.getenv("LANGSMITH_PROJECT", "chicago-sports-summarizer")
    
    # Wrap with @trace decorator from langsmith
    @trace(
        name=name,
        project_name=project_name,
        tags=tags or [],
        metadata=metadata or {}
    )
    def _traced_context():
        pass
    
    try:
        _traced_context()
        yield
    except Exception as e:
        logger.error(f"Error in traced run '{name}': {e}", exc_info=True)
        raise





def is_tracing_enabled() -> bool:
    """Check if LangSmith tracing is enabled."""
    return os.getenv("LANGSMITH_TRACING", "true").lower() in ("true", "1", "yes")


# ============================================================================
# Phase 4: Feedback Loops & Quality Metrics
# ============================================================================

class FeedbackMetrics:
    """Container for quality feedback metrics (Phase 4)."""
    
    def __init__(self, run_id: str, client: Optional[Client] = None):
        self.run_id = run_id
        self.client = client or get_langsmith_client()
        self.metrics: Dict[str, float] = {}
        self.comments: Dict[str, str] = {}
    
    def add_metric(self, key: str, score: float, comment: str = ""):
        """Record a quality metric.
        
        Args:
            key: Metric name (e.g., "summary_quality", "categorization_accuracy")
            score: Numeric score (typically 0-1 or 0-100)
            comment: Optional explanatory comment
        """
        self.metrics[key] = score
        if comment:
            self.comments[key] = comment
        logger.debug(f"Recorded metric {key}={score}")
    
    def add_evaluation_result(
        self,
        quality_score: float,
        relevance_score: float,
        coverage_score: float,
        comment: str = ""
    ):
        """Log article evaluation results (Phase 4).
        
        Args:
            quality_score: Content quality (0-1)
            relevance_score: Relevance to query (0-1)
            coverage_score: Topic coverage (0-1)
            comment: Evaluation notes
        """
        self.add_metric("quality_score", quality_score, comment)
        self.add_metric("relevance_score", relevance_score)
        self.add_metric("coverage_score", coverage_score)
        overall = (quality_score + relevance_score + coverage_score) / 3
        self.add_metric("overall_score", overall)
    
    def flush(self):
        """Send all accumulated metrics to LangSmith."""
        for key, score in self.metrics.items():
            comment = self.comments.get(key, "")
            add_run_feedback(self.client, self.run_id, key, score, comment)
        logger.info(f"Flushed {len(self.metrics)} metrics for run {self.run_id}")


def add_run_feedback(
    client: Optional[Client],
    run_id: str,
    key: str,
    score: float,
    comment: str = ""
):
    """Log quality feedback for a run (Phase 4).
    
    Args:
        client: LangSmith client
        run_id: Run ID to attach feedback to
        key: Feedback key (e.g., "quality_overall", "accuracy")
        score: Numeric score
        comment: Optional feedback comment
    """
    if not client or not run_id:
        return
    
    try:
        client.create_feedback(
            run_id=run_id,
            key=key,
            score=score,
            comment=comment
        )
        logger.debug(f"Feedback added to run {run_id}: {key}={score}")
    except Exception as e:
        logger.error(f"Failed to add feedback: {e}")


# ============================================================================
# Phase 5: Custom Metrics & Business Tracking
# ============================================================================

class RunMetrics:
    """Track custom business metrics for a run (Phase 5)."""
    
    def __init__(self, run_id: str):
        self.run_id = run_id
        self.metrics: Dict[str, Any] = {
            "start_time": datetime.now().isoformat(),
            "source_counts": {},
            "category_counts": {},
            "performance_metrics": {},
            "custom_metrics": {}
        }
    
    def record_article_source(self, source: str):
        """Track article source diversity."""
        self.metrics["source_counts"][source] = self.metrics["source_counts"].get(source, 0) + 1
    
    def record_category(self, category: str):
        """Track category distribution."""
        self.metrics["category_counts"][category] = self.metrics["category_counts"].get(category, 0) + 1
    
    def record_execution_time(self, phase: str, duration_seconds: float):
        """Track execution time per phase (Phase 5)."""
        if "execution_times" not in self.metrics:
            self.metrics["execution_times"] = {}
        self.metrics["execution_times"][phase] = duration_seconds
    
    def record_summary_metrics(
        self,
        num_articles: int,
        summary_length: int,
        avg_summary_quality: float
    ):
        """Record summary batch metrics."""
        self.metrics["custom_metrics"]["num_articles"] = num_articles
        self.metrics["custom_metrics"]["summary_length"] = summary_length
        self.metrics["custom_metrics"]["avg_quality"] = avg_summary_quality
    
    def get_summary(self) -> Dict[str, Any]:
        """Get metrics summary."""
        self.metrics["end_time"] = datetime.now().isoformat()
        return self.metrics


# ============================================================================
# Phase 6: Error Handling & Exception Tracing
# ============================================================================

class ErrorTracer:
    """Trace and report errors to LangSmith (Phase 6)."""
    
    def __init__(self, client: Optional[Client] = None):
        self.client = client or get_langsmith_client()
    
    def trace_error(
        self,
        error: Exception,
        run_id: str,
        error_type: str = "runtime_error",
        context: Optional[Dict[str, Any]] = None
    ):
        """Log an error to LangSmith with full context.
        
        Args:
            error: Exception that occurred
            run_id: Related run ID
            error_type: Category of error (e.g., "api_error", "validation_error")
            context: Additional context dict
        """
        if not self.client:
            return
        
        try:
            error_data = {
                "type": error_type,
                "message": str(error),
                "traceback": traceback.format_exc(),
                "context": context or {},
            }
            
            # Add as feedback tagged as error
            comment = f"{error_type}: {error_data.get('message', 'Unknown')}"
            self.client.create_feedback(
                run_id=run_id,
                key="error",
                score=0.0,  # 0.0 indicates failure
                comment=comment
            )
            
            logger.error(f"Error traced: {error_type} in run {run_id}: {error}")
        except Exception as e:
            logger.error(f"Failed to trace error: {e}")
    
    def safe_execute(
        self,
        func: Callable,
        run_id: str,
        error_context: str = "",
        *args,
        **kwargs
    ):
        """Execute a function with automatic error tracing.
        
        Args:
            func: Function to execute
            run_id: Run ID for error tracking
            error_context: Context description for error
            *args, **kwargs: Function arguments
        
        Returns:
            Function result, or None if error occurred
        """
        try:
            return func(*args, **kwargs)
        except Exception as e:
            self.trace_error(
                e,
                run_id,
                error_type="function_execution_error",
                context={"function": func.__name__, "context": error_context}
            )
            return None


# ============================================================================
# Phase 7: Batch Operations & Multi-Run Tracing
# ============================================================================

class BatchRunTracker:
    """Track related runs in a batch operation (Phase 7)."""
    
    def __init__(self, batch_id: Optional[str] = None, client: Optional[Client] = None):
        self.batch_id = batch_id or str(uuid.uuid4())
        self.client = client or get_langsmith_client()
        self.runs: List[str] = []
        self.batch_metadata: Dict[str, Any] = {
            "created_at": datetime.now().isoformat(),
            "batch_id": self.batch_id,
        }
    
    def add_run(self, run_id: str):
        """Link a run to this batch."""
        self.runs.append(run_id)
    
    def set_batch_metadata(self, key: str, value: Any):
        """Store batch-level metadata."""
        self.batch_metadata[key] = value
    
    def add_batch_tag(self, tag: str):
        """Add common tag to batch operations."""
        if "tags" not in self.batch_metadata:
            self.batch_metadata["tags"] = []
        self.batch_metadata["tags"].append(tag)
    
    def get_batch_summary(self) -> Dict[str, Any]:
        """Get summary of batch operations."""
        return {
            "batch_id": self.batch_id,
            "run_count": len(self.runs),
            "run_ids": self.runs,
            "metadata": self.batch_metadata,
        }


# ============================================================================
# Phase 8: Context & Documentation Utilities
# ============================================================================

class ObservabilityContext:
    """Unified observability context for a complete run (Phase 8)."""
    
    def __init__(self, run_name: str, client: Optional[Client] = None):
        self.run_name = run_name
        self.run_id = str(uuid.uuid4())
        self.client = client or get_langsmith_client()
        self.feedback_metrics = FeedbackMetrics(self.run_id, self.client)
        self.run_metrics = RunMetrics(self.run_id)
        self.error_tracer = ErrorTracer(self.client)
        self.batch_tracker = BatchRunTracker(client=self.client)
    
    def finalize(self) -> Dict[str, Any]:
        """Finalize and summarize all collected metrics."""
        self.feedback_metrics.flush()
        
        summary = {
            "run_id": self.run_id,
            "run_name": self.run_name,
            "metrics": self.run_metrics.get_summary(),
            "batch": self.batch_tracker.get_batch_summary(),
        }
        
        logger.info(f"Run {self.run_id} finalized: {len(self.feedback_metrics.metrics)} feedback metrics recorded")
        return summary


@contextmanager
def observability_context(
    run_name: str,
    project_name: Optional[str] = None,
    batch_id: Optional[str] = None,
):
    """Complete observability context manager (Phases 1-8).
    
    Usage:
        with observability_context("daily_summary") as obs:
            obs.run_metrics.record_source("rss_feed")
            obs.feedback_metrics.add_metric("quality", 0.85)
            # ... run code ...
            summary = obs.finalize()
    """
    project_name = project_name or os.getenv("LANGSMITH_PROJECT", "chicago-sports-summarizer")
    client = get_langsmith_client()
    obs = ObservabilityContext(run_name, client)
    
    if batch_id:
        obs.batch_tracker.batch_id = batch_id
    
    try:
        yield obs
    except Exception as e:
        logger.error(f"Error in observability context: {e}", exc_info=True)
        obs.error_tracer.trace_error(
            e,
            obs.run_id,
            "context_execution_error",
            context={"run_name": run_name}
        )
        raise
    finally:
        obs.finalize()


def get_observability_info() -> Dict[str, str]:
    """Get current observability configuration info (Phase 8 - help docs).
    
    Returns:
        Dict with enabled status, API key status, project name, sampling rate
    """
    return {
        "enabled": str(is_tracing_enabled()),
        "api_key_configured": bool(os.getenv("LANGSMITH_API_KEY")),
        "project": os.getenv("LANGSMITH_PROJECT", "chicago-sports-summarizer"),
        "sampling_rate": os.getenv("LANGSMITH_SAMPLING_RATE", "1.0"),
        "environment": os.getenv("ENV", "development"),
    }
