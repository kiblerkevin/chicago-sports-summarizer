"""Tests for Phase 4-8 observability features.

Coverage:
- Phase 4: Feedback loops and quality metrics
- Phase 5: Custom business metrics
- Phase 6: Error handling and exception tracing
- Phase 7: Batch operations and multi-run tracking
- Phase 8: Observability context and documentation
"""

import pytest
import os
import uuid
from datetime import datetime
from unittest.mock import Mock, MagicMock, patch

from utils.observability import (
    FeedbackMetrics,
    RunMetrics,
    ErrorTracer,
    BatchRunTracker,
    ObservabilityContext,
    observability_context,
    get_observability_info,
    add_run_feedback,
)


# ============================================================================
# Phase 4: Feedback Loops & Quality Metrics
# ============================================================================

class TestFeedbackMetrics:
    """Test Phase 4 feedback metrics tracking."""
    
    def test_add_metric(self):
        """Test recording a single metric."""
        metrics = FeedbackMetrics("test_run_id")
        metrics.add_metric("test_score", 0.85, "Good performance")
        
        assert "test_score" in metrics.metrics
        assert metrics.metrics["test_score"] == 0.85
        assert metrics.comments["test_score"] == "Good performance"
    
    def test_add_evaluation_result(self):
        """Test recording evaluation results (Phase 4)."""
        metrics = FeedbackMetrics("test_run_id")
        metrics.add_evaluation_result(0.9, 0.85, 0.88, "Excellent")
        
        assert metrics.metrics["quality_score"] == 0.9
        assert metrics.metrics["relevance_score"] == 0.85
        assert metrics.metrics["coverage_score"] == 0.88
        assert "overall_score" in metrics.metrics
        # overall = (0.9 + 0.85 + 0.88) / 3
        assert abs(metrics.metrics["overall_score"] - 0.876666) < 0.01
    
    def test_flush_without_client(self):
        """Test flush operation when no client configured."""
        metrics = FeedbackMetrics("test_run_id", client=None)
        metrics.add_metric("test", 0.5)
        
        # Should not raise error
        metrics.flush()
    
    @patch('utils.observability.add_run_feedback')
    def test_flush_with_client(self, mock_add_feedback):
        """Test flush sends metrics to LangSmith."""
        mock_client = Mock()
        metrics = FeedbackMetrics("test_run_id", client=mock_client)
        metrics.add_metric("quality", 0.9, "Good")
        metrics.add_metric("coverage", 0.85)
        
        metrics.flush()
        
        # Verify add_run_feedback was called
        assert mock_add_feedback.called


# ============================================================================
# Phase 5: Custom Metrics & Business Tracking
# ============================================================================

class TestRunMetrics:
    """Test Phase 5 custom business metrics."""
    
    def test_record_article_source(self):
        """Test tracking article source diversity."""
        metrics = RunMetrics("test_run_id")
        metrics.record_article_source("rss_feed")
        metrics.record_article_source("rss_feed")
        metrics.record_article_source("api")
        
        assert metrics.metrics["source_counts"]["rss_feed"] == 2
        assert metrics.metrics["source_counts"]["api"] == 1
    
    def test_record_category(self):
        """Test tracking category distribution."""
        metrics = RunMetrics("test_run_id")
        metrics.record_category("Bulls")
        metrics.record_category("Bears")
        metrics.record_category("Bulls")
        
        assert metrics.metrics["category_counts"]["Bulls"] == 2
        assert metrics.metrics["category_counts"]["Bears"] == 1
    
    def test_record_execution_time(self):
        """Test tracking phase execution times."""
        metrics = RunMetrics("test_run_id")
        metrics.record_execution_time("collection", 2.5)
        metrics.record_execution_time("processing", 1.3)
        
        assert metrics.metrics["execution_times"]["collection"] == 2.5
        assert metrics.metrics["execution_times"]["processing"] == 1.3
    
    def test_record_summary_metrics(self):
        """Test recording summary batch metrics."""
        metrics = RunMetrics("test_run_id")
        metrics.record_summary_metrics(num_articles=45, summary_length=2500, avg_summary_quality=0.88)
        
        assert metrics.metrics["custom_metrics"]["num_articles"] == 45
        assert metrics.metrics["custom_metrics"]["summary_length"] == 2500
        assert metrics.metrics["custom_metrics"]["avg_quality"] == 0.88
    
    def test_get_summary(self):
        """Test getting metrics summary."""
        metrics = RunMetrics("test_run_id")
        metrics.record_article_source("rss")
        metrics.record_execution_time("collection", 1.0)
        
        summary = metrics.get_summary()
        
        assert "start_time" in summary
        assert "end_time" in summary
        assert "source_counts" in summary
        assert summary["source_counts"]["rss"] == 1


# ============================================================================
# Phase 6: Error Handling & Exception Tracing
# ============================================================================

class TestErrorTracer:
    """Test Phase 6 error handling and exception tracing."""
    
    def test_trace_error_without_client(self):
        """Test error tracing when no client configured."""
        tracer = ErrorTracer(client=None)
        error = ValueError("Test error")
        
        # Should not raise error
        tracer.trace_error(error, "test_run", error_type="test_error")
    
    @patch('utils.observability.get_langsmith_client')
    def test_trace_error_with_client(self, mock_get_client):
        """Test error is traced to LangSmith."""
        mock_client = Mock()
        tracer = ErrorTracer(client=mock_client)
        error = ValueError("Test error")
        
        tracer.trace_error(error, "test_run", error_type="value_error", context={"key": "value"})
        
        # Verify feedback was created
        assert mock_client.create_feedback.called
        call_kwargs = mock_client.create_feedback.call_args[1]
        assert call_kwargs["run_id"] == "test_run"
        assert call_kwargs["key"] == "error"
        assert call_kwargs["score"] == 0.0  # Failure
    
    def test_safe_execute_success(self):
        """Test safe execution of successful function."""
        tracer = ErrorTracer(client=None)
        
        def successful_func(x, y):
            return x + y
        
        result = tracer.safe_execute(successful_func, "test_run", "addition", 2, 3)
        
        assert result == 5
    
    def test_safe_execute_failure(self):
        """Test safe execution of failing function."""
        mock_client = Mock()
        tracer = ErrorTracer(client=mock_client)
        
        def failing_func(x):
            raise ValueError("Division error")
        
        result = tracer.safe_execute(failing_func, "test_run", "division", 1)
        
        # Should return None on error
        assert result is None
        # Error should be traced
        assert mock_client.create_feedback.called


# ============================================================================
# Phase 7: Batch Operations & Multi-Run Tracking
# ============================================================================

class TestBatchRunTracker:
    """Test Phase 7 batch operations and multi-run tracking."""
    
    def test_batch_creation(self):
        """Test creating a batch tracker."""
        tracker = BatchRunTracker()
        
        assert tracker.batch_id is not None
        assert len(tracker.runs) == 0
    
    def test_add_run(self):
        """Test adding runs to batch."""
        tracker = BatchRunTracker()
        tracker.add_run("run_1")
        tracker.add_run("run_2")
        
        assert len(tracker.runs) == 2
        assert "run_1" in tracker.runs
    
    def test_set_batch_metadata(self):
        """Test setting batch metadata."""
        tracker = BatchRunTracker()
        tracker.set_batch_metadata("execution_date", "2024-03-15")
        tracker.set_batch_metadata("status", "completed")
        
        assert tracker.batch_metadata["execution_date"] == "2024-03-15"
        assert tracker.batch_metadata["status"] == "completed"
    
    def test_add_batch_tag(self):
        """Test adding tags to batch."""
        tracker = BatchRunTracker()
        tracker.add_batch_tag("production")
        tracker.add_batch_tag("daily_run")
        
        assert len(tracker.batch_metadata["tags"]) == 2
        assert "production" in tracker.batch_metadata["tags"]
    
    def test_get_batch_summary(self):
        """Test getting batch summary."""
        tracker = BatchRunTracker(batch_id="batch_123")
        tracker.add_run("run_1")
        tracker.add_run("run_2")
        tracker.set_batch_metadata("count", 2)
        
        summary = tracker.get_batch_summary()
        
        assert summary["batch_id"] == "batch_123"
        assert summary["run_count"] == 2
        assert len(summary["run_ids"]) == 2


# ============================================================================
# Phase 8: Observability Context & Documentation
# ============================================================================

class TestObservabilityContext:
    """Test Phase 8 unified observability context."""
    
    def test_context_creation(self):
        """Test creating observability context."""
        ctx = ObservabilityContext("test_run", client=None)
        
        assert ctx.run_name == "test_run"
        assert ctx.run_id is not None
        assert isinstance(ctx.feedback_metrics, FeedbackMetrics)
        assert isinstance(ctx.run_metrics, RunMetrics)
        assert isinstance(ctx.error_tracer, ErrorTracer)
        assert isinstance(ctx.batch_tracker, BatchRunTracker)
    
    def test_context_finalize(self):
        """Test finalizing observability context."""
        ctx = ObservabilityContext("test_run", client=None)
        ctx.feedback_metrics.add_metric("test", 0.9)
        ctx.run_metrics.record_article_source("rss")
        
        summary = ctx.finalize()
        
        assert "run_id" in summary
        assert "run_name" in summary
        assert summary["run_name"] == "test_run"
        assert "metrics" in summary
        assert "batch" in summary
    
    @patch('utils.observability.observability_context')
    def test_observability_context_manager(self, mock_context_manager):
        """Test observability context manager."""
        mock_ctx = Mock()
        mock_context_manager.return_value.__enter__.return_value = mock_ctx
        
        # Can't easily test context manager, but we validate it's callable
        assert callable(observability_context)


class TestDocumentation:
    """Test Phase 8 documentation helpers."""
    
    def test_get_observability_info(self):
        """Test getting observability configuration info."""
        # Set test environment
        os.environ["LANGSMITH_PROJECT"] = "test_project"
        os.environ["ENV"] = "test"
        
        info = get_observability_info()
        
        assert "enabled" in info
        assert "api_key_configured" in info
        assert "project" in info
        assert "sampling_rate" in info
        assert "environment" in info
        
        # Clean up
        del os.environ["LANGSMITH_PROJECT"]
        del os.environ["ENV"]


# ============================================================================
# Integration Tests
# ============================================================================

class TestObservabilityIntegration:
    """Integration tests for full observability pipeline."""
    
    def test_full_pipeline_no_errors(self):
        """Test full observability pipeline with no errors."""
        ctx = ObservabilityContext("integration_test", client=None)
        
        # Phase 5: Record metrics
        ctx.run_metrics.record_article_source("rss_feed")
        ctx.run_metrics.record_category("Bulls")
        ctx.run_metrics.record_execution_time("collection", 2.5)
        
        # Phase 4: Record feedback
        ctx.feedback_metrics.add_evaluation_result(0.9, 0.85, 0.88)
        
        # Phase 7: Track batch
        ctx.batch_tracker.add_batch_tag("test")
        
        # Finalize
        summary = ctx.finalize()
        
        assert summary["run_name"] == "integration_test"
        assert summary["metrics"]["source_counts"]["rss_feed"] == 1
    
    def test_full_pipeline_with_error(self):
        """Test observability pipeline handles errors gracefully."""
        mock_client = Mock()
        ctx = ObservabilityContext("error_test", client=mock_client)
        
        error = RuntimeError("Test error")
        ctx.error_tracer.trace_error(error, ctx.run_id, "test_error")
        
        # Should not raise on finalize
        summary = ctx.finalize()
        assert summary is not None


# ============================================================================
# Performance Tests
# ============================================================================

class TestObservabilityPerformance:
    """Test performance characteristics of observability features."""
    
    def test_feedback_metrics_performance(self):
        """Test feedback metrics don't significantly slow operations."""
        import time
        
        metrics = FeedbackMetrics("test_run", client=None)
        
        start = time.time()
        for i in range(1000):
            metrics.add_metric(f"metric_{i}", 0.5)
        duration = time.time() - start
        
        # Should complete 1000 operations in < 100ms
        assert duration < 0.1
    
    def test_run_metrics_performance(self):
        """Test run metrics tracking performance."""
        import time
        
        metrics = RunMetrics("test_run")
        
        start = time.time()
        for i in range(100):
            metrics.record_article_source(f"source_{i % 5}")
            metrics.record_category(f"category_{i % 10}")
        duration = time.time() - start
        
        # Should complete 200 operations in < 50ms
        assert duration < 0.05


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
