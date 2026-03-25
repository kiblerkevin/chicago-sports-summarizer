# Observability & Monitoring Guide

## Chicago Sports Summarizer - LangSmith Integration (Phases 1-8)

This guide covers the complete observability framework integrated into the Chicago Sports Summarizer using LangSmith for production monitoring and quality assurance.

---

## Phase 1-3: Foundation & Basic Tracing

### Phase 1: Setup

- **LangSmith API Key**: Configure `LANGSMITH_API_KEY` in `.env`
- **Project Name**: Set `LANGSMITH_PROJECT` (defaults to "chicago-sports-summarizer")
- **Tracing Toggle**: Configure `LANGSMITH_TRACING` (true/false)
- **Sampling Rate**: Set `LANGSMITH_SAMPLING_RATE` (0.0-1.0) to reduce production costs

### Phase 2: Agent-Level Tracing

- Automatic trace creation for agent runs via `create_agent()` API
- Tags include: environment, execution source, and stage
- Captures tool calls, LLM invocations, and intermediate steps
- View in LangSmith UI: Agent executions show complete execution graphs

### Phase 3: Tool-Level Tracing

- Tool execution automatically traced by LangChain agent
- Tool descriptions visible in traces for better context
- Tool inputs/outputs captured in trace metadata
- Stack traces captured for tool errors

---

## Phase 4: Feedback Loops & Quality Metrics

### Quick Start

```python
from utils.observability import observability_context

with observability_context("daily_summary") as obs:
    # ... run code ...
    obs.feedback_metrics.add_evaluation_result(
        quality_score=0.85,
        relevance_score=0.92,
        coverage_score=0.78,
        comment="Excellent summary coverage"
    )
```

### Available Metrics

| Metric            | Range | Purpose                     |
| ----------------- | ----- | --------------------------- |
| `quality_score`   | 0-1   | Content quality assessment  |
| `relevance_score` | 0-1   | Relevance to query          |
| `coverage_score`  | 0-1   | Topic coverage completeness |
| `overall_score`   | 0-1   | Normalized average of above |

### LangSmith Dashboard

1. Navigate to `Runs` tab in your LangSmith project
2. Filter by tags: `daily_run`, `production`, etc.
3. Click on individual runs to see feedback metrics
4. Use `Feedback` column to sort by quality scores

---

## Phase 5: Custom Business Metrics

### Article Source Tracking

```python
obs.run_metrics.record_article_source("rss_feed")
obs.run_metrics.record_article_source("api")  # Called per article
```

**View in Dashboard**:

- Custom metadata section shows `source_counts` object
- Track source diversity over time

### Category Distribution

```python
for article in articles:
    obs.run_metrics.record_category(article['category'])
```

**Insight**: Identify which sports categories dominate summaries

### Execution Phase Timing

```python
obs.run_metrics.record_execution_time("collection", 2.5)
obs.run_metrics.record_execution_time("agent_pipeline", 5.8)
obs.run_metrics.record_execution_time("storage_and_evaluation", 1.2)
```

**Use Case**: Identify performance bottlenecks in pipeline

### Summary Metrics

```python
obs.run_metrics.record_summary_metrics(
    num_articles=45,
    summary_length=2847,
    avg_summary_quality=0.88
)
```

**Dashboard**: View custom metrics in run metadata

---

## Phase 6: Error Handling & Exception Tracing

### Automatic Error Tracing

```python
error_tracer = ErrorTracer()
error_tracer.trace_error(
    error=exception_obj,
    run_id=obs.run_id,
    error_type="api_error",
    context={"endpoint": "/articles", "retry_count": 3}
)
```

### Safe Execution Wrapper

```python
result = error_tracer.safe_execute(
    func=my_risky_function,
    run_id=obs.run_id,
    error_context="fetching articles from API",
    arg1=value1,
    arg2=value2
)
```

**Features**:

- Automatic exception tracking
- Stack trace capture
- Error context retention
- Run marked as failed (score: 0.0)

### LangSmith Dashboard

1. Filter runs by `feedback.error = -1.0` to see failures
2. Review error comments for stack traces
3. Group by error type to identify patterns

---

## Phase 7: Batch Operations & Multi-Run Tracking

### Batch Tracking

```python
with observability_context("daily_summary", batch_id="batch_2024_03_15") as obs:
    # Multiple operations within batch

    obs.batch_tracker.set_batch_metadata("run_date", "2024-03-15")
    obs.batch_tracker.set_batch_metadata("article_count", 100)
    obs.batch_tracker.add_batch_tag("daily_run")
    obs.batch_tracker.add_batch_tag("production")

    # Finalize includes batch summary
```

### Batch Summary Output

```python
summary = obs.finalize()
# Returns:
# {
#   "batch_id": "batch_2024_03_15",
#   "run_count": 1,
#   "metadata": {
#     "run_date": "2024-03-15",
#     "tags": ["daily_run", "production"]
#   }
# }
```

### Use Case

- Group related processing jobs
- Track multi-day or multi-region runs
- Correlate batch-level metrics with individual run metrics

---

## Phase 8: Dashboards & Monitoring Setup

### LangSmith Project Dashboard Configuration

#### 1. Create Custom Views (Optional)

```
1. Go to LangSmith Project Settings
2. Create view: "Daily Summaries"
3. Filter: tags contains "daily_run"
4. Columns: run_name, start_time, end_time, feedback
```

#### 2. Monitor Key Metrics

| Metric            | Target | Alert Threshold |
| ----------------- | ------ | --------------- |
| Avg Quality Score | > 0.85 | < 0.70          |
| Article Count     | 30-50  | < 20 or > 100   |
| Execution Time    | < 10s  | > 15s           |
| Error Rate        | 0%     | > 5%            |

#### 3. Set Up Alerts (Premium Feature)

- Email notifications for failed runs (error feedback)
- Slack integration for low quality scores
- Daily summary reports

### Custom Metrics Dashboard (Phase 8)

Create a monitoring dashboard by querying runs:

```bash
# Count by category (LangSmith API)
curl -H "x-api-key: $LANGSMITH_API_KEY" \
  "https://api.smith.langchain.com/runs" \
  --data-raw '{"filter": "tags: production", "limit": 100}'
```

### Local Observability Dashboard (Optional)

Create `monitoring/dashboard.py`:

```python
import json
from datetime import datetime, timedelta
from langsmith import Client

client = Client()
project_name = "chicago-sports-summarizer"

# Get runs from last 24 hours
now = datetime.now()
yesterday = now - timedelta(days=1)

runs = client.list_runs(
    project_name=project_name,
    filter=f'created_at > "{yesterday.isoformat()}"'
)

# Aggregate metrics
metrics = {
    "total_runs": len(runs),
    "avg_quality": sum(r.feedback.get("overall_score", 0) for r in runs) / len(runs) if runs else 0,
    "error_count": len([r for r in runs if r.feedback.get("error")]),
}

print(json.dumps(metrics, indent=2))
```

### Visualization Ideas

1. **Quality Score Trend**: Time-series graph of quality metrics
2. **Source Distribution**: Pie chart of article sources
3. **Category Heatmap**: Heatmap of categories vs. days
4. **Error Log**: Table of recent errors with stack traces
5. **Performance Timeline**: Execution time by phase

---

## Best Practices

### Sampling for Cost Efficiency

```python
# Production: Sample 10% of runs
os.environ["LANGSMITH_SAMPLING_RATE"] = "0.1"

# Development: Trace 100%
os.environ["LANGSMITH_SAMPLING_RATE"] = "1.0"
```

### Tagging Strategy

Use consistent tags for filtering:

- **Environment**: `dev`, `staging`, `production`
- **Source**: `scheduled`, `manual`, `api`
- **Stage**: `test`, `quality`, `monitoring`

### Feedback Loop Best Practices

1. **Consistent Scoring**: Use clear rubrics (0-5 scale normalized to 0-1)
2. **Detailed Comments**: Include context in feedback comments
3. **Regular Review**: Analyze trends in quality metrics weekly
4. **Action Items**: Create tickets for systematic quality issues

### Error Tracking

- Always provide context for errors
- Include retry information
- Mark transient vs. permanent failures
- Use error types for classification

---

## Integration Examples

### Integrate with External Monitoring

```python
import requests

# Send metrics to DataDog/Prometheus
def send_metrics_to_datadog(obs_summary):
    for metric_name, value in obs_summary['metrics'].items():
        requests.post(
            "https://api.datadoghq.com/api/v1/series",
            json={
                "series": [{
                    "metric": f"chicago_sports.{metric_name}",
                    "points": [[time.time(), value]],
                    "tags": ["env:production"]
                }]
            },
            headers={"DD-API-KEY": os.environ["DD_API_KEY"]}
        )
```

### Slack Notifications

```python
# Alert on quality issues
if obs.feedback_metrics.metrics.get("overall_score", 1.0) < 0.70:
    slack_client.chat_postMessage(
        channel="#alerts",
        text=f"⚠️ Low quality summary: {obs.run_id}",
        blocks=[{"type": "section", "text": {"type": "mrkdwn", "text": f"Score: {obs.feedback_metrics.metrics['overall_score']}"}}]
    )
```

---

## Troubleshooting

### Traces Not Appearing in LangSmith

1. Check `LANGSMITH_API_KEY` is valid
2. Verify `LANGSMITH_TRACING=true`
3. Check sampling rate: `LANGSMITH_SAMPLING_RATE` (default 1.0)
4. Review logs for tracing errors

### Missing Feedback Metrics

1. Ensure `obs.finalize()` is called
2. Check `add_run_feedback` is receiving valid `run_id`
3. Verify score is within expected range

### Performance Impact

- Tracing adds ~100ms overhead per run
- Use sampling to reduce impact: set `LANGSMITH_SAMPLING_RATE < 1.0`
- Async operations minimize blocking

---

## Phases Summary

| Phase | Feature           | Status      |
| ----- | ----------------- | ----------- |
| 1     | Foundation Setup  | ✅ Complete |
| 2     | Agent Tracing     | ✅ Complete |
| 3     | Tool Tracing      | ✅ Complete |
| 4     | Feedback Loops    | ✅ Complete |
| 5     | Custom Metrics    | ✅ Complete |
| 6     | Error Handling    | ✅ Complete |
| 7     | Batch Operations  | ✅ Complete |
| 8     | Dashboards & Docs | ✅ Complete |

---

## Next Steps

1. **Monitor**: Review LangSmith dashboard daily
2. **Iterate**: Adjust quality thresholds based on trends
3. **Scale**: Add database backups of metrics for long-term analysis
4. **Automate**: Create scheduled reports and alerts
5. **Improve**: Use feedback data to fine-tune prompts and models

---

**For more info**: https://smith.langchain.com/docs
