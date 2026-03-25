# Chicago Sports Summarizer

An AI agent built with LangChain that automatically collects, categorizes, and summarizes Chicago sports news daily.

## Overview

This agent monitors multiple news sources for Chicago sports teams (Bulls, Bears, Cubs, White Sox, Blackhawks, Fire, Sky), organizes content into reader-friendly topics, and generates HTML summaries for blog publication after human review.

## Features

### Phase 1-3: Core Pipeline & LangSmith Foundation ✅

- Multi-source news collection (RSS feeds, NewsAPI)
- Intelligent deduplication using semantic embeddings
- SQLite database storage with full ORM
- Fully async LangChain agent (ReAct pattern)
- Dynamic topic categorization and summarization
- **LangSmith observability**: Foundation setup, agent tracing, tool tracing

### Phase 4-8: Production Observability ✅

- **Phase 4**: Feedback loops and quality metrics capture
- **Phase 5**: Custom business metrics (source tracking, category distribution, performance timing)
- **Phase 6**: Automatic error handling and exception tracing
- **Phase 7**: Batch operations and multi-run correlation
- **Phase 8**: Dashboards, monitoring guides, and integration patterns

### Planned Future Phases

- Email review workflow integration
- WordPress posting automation
- Advanced drift detection
- Custom analytics dashboards

## Project Structure

```
chicago-sports-summarizer/
├── config/              # Configuration files
│   ├── sources.yaml     # News sources
│   ├── topics.yaml      # Topic taxonomy
│   └── llm_config.yaml  # LLM settings
├── src/
│   ├── agent/           # LangChain agent
│   ├── collectors/      # News collection
│   ├── processing/      # Deduplication, categorization
│   ├── output/          # HTML, email, WordPress
│   ├── monitoring/      # Quality metrics, drift
│   ├── storage/         # Database models
│   └── utils/           # Logging, helpers
├── data/                # SQLite database, archives
├── tests/               # Unit tests
└── scripts/             # Setup and execution scripts
```

## Setup

### Prerequisites

- Python 3.10+
- pip
- Virtual environment support

### Installation

1. **Clone and navigate to project:**

```bash
cd /Users/kevin/Documents/projects/chicago-sports-summarizer
```

2. **Run setup script:**

```bash
chmod +x scripts/setup.sh
bash scripts/setup.sh
```

3. **Configure environment variables:**

```bash
# Edit .env file with your API keys
nano .env
```

Required API keys:

- `NEWSAPI_KEY` - Get from [newsapi.org](https://newsapi.org) (free tier available)
- `ANTHROPIC_API_KEY` - Get from [console.anthropic.com](https://console.anthropic.com)
- `GOOGLE_API_KEY` - Get from [ai.google.dev](https://ai.google.dev)

Observability (LangSmith - Phases 1-8):

- `LANGSMITH_API_KEY` - Get from [smith.langchain.com](https://smith.langchain.com)
- `LANGSMITH_PROJECT` - Project name (defaults to "chicago-sports-summarizer")
- `LANGSMITH_TRACING` - Enable tracing (true/false, default: true)
- `LANGSMITH_SAMPLING_RATE` - Reduce costs in production (0.0-1.0, default: 1.0)

Optional (for future phases):

- `SERPAPI_KEY` - For Google News integration
- `WORDPRESS_*` - For blog posting
- `EMAIL_*` - For review workflow

## Usage

### Manual Execution

```bash
# Activate virtual environment
source venv/bin/activate

# Run Phase 1 (collection and deduplication)
python src/main.py

# Deactivate when done
deactivate
```

### Automated Daily Execution

```bash
# Make run script executable
chmod +x scripts/run_daily.sh

# Add to crontab for 2 PM daily execution
crontab -e

# Add this line:
0 14 * * * cd /Users/kevin/Documents/projects/chicago-sports-summarizer && ./scripts/run_daily.sh
```

## Configuration

### Adjust Time Window

Edit `config/sources.yaml`:

```yaml
collection:
  lookback_hours: 24 # Change as needed
```

### Enable/Disable News Sources

Edit `config/sources.yaml`:

```yaml
rss_feeds:
  - name: "ESPN Chicago"
    enabled: true # Set to false to disable
```

### Change LLM Provider (Phase 2+)

Edit `config/llm_config.yaml`:

```yaml
primary_provider: "claude" # or "gemini"
```

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src tests/

# Run specific test file
pytest tests/test_collectors.py
```

## Development Status

**Current Phase:** Phase 1-8 - Complete Implementation ✅

**Completed:**

- ✅ Project structure and configuration
- ✅ Multi-source news collection (RSS, NewsAPI)
- ✅ Semantic deduplication with embeddings
- ✅ SQLite database with ORM (Article, Summary, QualityMetric)
- ✅ Logging system
- ✅ LangChain 1.2.13+ integration with latest APIs
- ✅ Fully async agent pipeline (ReAct pattern)
  - AsyncChain wrapper for sync chain invocation
  - Async Categorizer and Summarizer
  - Async tool execution (fetch_news, categorize, summarize, evaluate)
  - Async AgentOrchestrator with `create_agent()` API
- ✅ Structured JSON output parsing (Pydantic schemas, JsonOutputParser)
- ✅ Comprehensive async test coverage (16 tests passing)
- ✅ **Phase 1-3 LangSmith Integration**:
  - ObservabilityConfig with environment-based settings
  - Foundation: langsmith package, client setup, utilities
  - Agent-level automatic tracing via `create_agent()`
  - Tool-level observability
- ✅ **Phase 4-8 Production Observability**:
  - FeedbackMetrics class for quality evaluation scoring
  - RunMetrics for custom business metrics tracking
  - ErrorTracer for exception handling and run failure marking
  - BatchRunTracker for multi-run correlation
  - ObservabilityContext unified wrapper (all phases 1-8)
  - Comprehensive monitoring guide with dashboard setup

**Architecture:**

- Phases 1-3: Collection → Processing → LangSmith Foundation
- Phases 4-8: Quality Feedback → Custom Metrics → Error Tracking → Batch Correlation → Dashboards

**Documentation:**

- [OBSERVABILITY_GUIDE.md](docs/OBSERVABILITY_GUIDE.md) - Complete Phase 1-8 implementation guide
- [STATEMENT_OF_WORK.md](STATEMENT_OF_WORK.md) - Project requirements
- [config/](config/) - YAML configuration examples

**Next Steps:**

- Email review workflow
- WordPress integration
- Advanced alerting setup
- Metrics persistence layer

## Architecture

```
News Sources → Collectors → Deduplicator → Database
                                              ↓
                                         LangChain Agent
                                              ↓
                                    Categorizer + Summarizer
                                              ↓
                                      Email Review → WordPress
                                              ↓
                                    Quality Monitoring
```

## Storage Requirements

- **Daily:** ~150 KB
- **Monthly:** ~4.5 MB
- **Yearly:** ~55 MB (articles only)
- **Total (1 year):** ~150 MB (with logs and metrics)

## Cost Estimates

**Current (Phase 1):**

- Free (using free tier APIs)

**Future (All Phases):**

- LLM APIs: $20-50/month
- News APIs: Free tier sufficient
- Total: ~$20-50/month

## Documentation

- [Observability & Monitoring Guide](docs/OBSERVABILITY_GUIDE.md) - Phases 1-8, dashboards, best practices
- [Statement of Work](STATEMENT_OF_WORK.md) - Comprehensive project plan
- [Configuration Guide](config/) - YAML configuration files
- [LangSmith Setup Guide](docs/OBSERVABILITY_GUIDE.md#phase-1-3-foundation--basic-tracing) - Quick start

## Recent Changes (LangChain Migration)

### Async Architecture

The agent pipeline now fully supports async/await patterns for improved concurrency:

- **`src/utils/async_chain.py`**: Wraps sync chain.invoke() calls in threadpool for async compatibility
- **`src/processing/categorizer.py`**: `Categorizer.categorize()` is now async
- **`src/processing/summarizer.py`**: `Summarizer.summarize()` and `_summarize_topic()` are async
- **`src/agent/tools.py`**: All tools (fetch_news, categorize_articles, generate_summary, evaluate_summary) are async
- **`src/agent/orchestrator.py`**: Uses new `create_agent()` API with async `run()` method
- **`src/main.py`**: Entry point wrapped with `asyncio.run()` for async execution

### Structured Output

Prompts now include Pydantic schemas for type-safe JSON parsing:

- **`CategorizationResult`**: Validates topic assignments with confidence scores
- **`EvaluationResult`**: Enforces quality metric structure (accuracy, completeness, readability, source_diversity)
- Uses `JsonOutputParser` for automatic validation

### Testing

Added comprehensive async test coverage:

- 7 new async tests in `tests/test_agent_async.py`
- Tests for async tool execution, categorizer, summarizer, and orchestrator
- All 16 tests passing (9 existing + 7 new)

## Troubleshooting

### No articles collected

- Check API keys in `.env`
- Verify RSS feed URLs are accessible
- Check logs in `logs/` directory

### Database errors

- Delete `data/articles.db` and re-run setup
- Check file permissions

### Import errors

- Ensure virtual environment is activated
- Reinstall dependencies: `pip install -r requirements.txt`

## Contributing

This is a personal project, but suggestions are welcome via issues.

## License

MIT License - See LICENSE file for details

## Contact

For questions or issues, please open a GitHub issue.

---

**Version:** 0.1.0 (Phase 1)  
**Last Updated:** 2024
