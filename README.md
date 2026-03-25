# Chicago Sports Summarizer

An AI agent built with LangChain that automatically collects, categorizes, and summarizes Chicago sports news daily.

## Overview

This agent monitors multiple news sources for Chicago sports teams (Bulls, Bears, Cubs, White Sox, Blackhawks, Fire, Sky), organizes content into reader-friendly topics, and generates HTML summaries for blog publication after human review.

## Features

### Phase 1 (Current) ✅
- Multi-source news collection (RSS feeds, NewsAPI)
- Intelligent deduplication using semantic embeddings
- SQLite database storage
- Configurable lookback windows
- Comprehensive logging

### Phase 2 (In Progress)
- LangChain agent with async ReAct pattern
- Dynamic topic categorization via async chains
- Context-aware summarization with AsyncChain wrapper
- LLM provider abstraction (Claude/Gemini with fallback)
- Structured JSON output parsing with Pydantic schemas

### Phase 3 (Planned)
- Email review workflow
- WordPress integration
- Approval/rejection handling

### Phase 4 (Planned)
- Quality monitoring
- Drift detection
- Weekly reporting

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
  lookback_hours: 24  # Change as needed
```

### Enable/Disable News Sources

Edit `config/sources.yaml`:
```yaml
rss_feeds:
  - name: "ESPN Chicago"
    enabled: true  # Set to false to disable
```

### Change LLM Provider (Phase 2+)

Edit `config/llm_config.yaml`:
```yaml
primary_provider: "claude"  # or "gemini"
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

**Current Phase:** Phase 2 - LangChain Agent with Async Migration ✅

**Completed:**
- ✅ Project structure
- ✅ Configuration management
- ✅ RSS feed collection
- ✅ NewsAPI integration
- ✅ Semantic deduplication
- ✅ Database schema
- ✅ Logging system
- ✅ Basic tests
- ✅ LangChain 1.2.13+ integration
- ✅ Fully async agent pipeline (Categorizer, Summarizer, Tools, Orchestrator)
- ✅ AsyncChain wrapper for sync chain invocation
- ✅ Structured JSON output parsing with Pydantic schemas
- ✅ Async unit tests with pytest-asyncio (16 tests passing)

**Next Steps:**
- Email review workflow integration
- WordPress posting
- Quality monitoring dashboard
- LangSmith observability hooks
- Performance optimization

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

- [Statement of Work](STATEMENT_OF_WORK.md) - Comprehensive project plan
- [Configuration Guide](config/) - YAML configuration files
- [LangChain Migration Guide](MIGRATION.md) - Async patterns and refactoring details
- [API Documentation](docs/) - Coming soon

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
