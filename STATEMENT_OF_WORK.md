# Chicago Sports Summarizer - Statement of Work

## Executive Summary

An AI agent built with LangChain that automatically collects, categorizes, and summarizes Chicago sports news daily. The agent organizes content into reader-friendly topics, generates HTML summaries, and posts to WordPress after email-based human review.

---

## 1. Project Overview

### 1.1 Objectives
- Aggregate Chicago sports news from multiple sources daily
- Categorize articles into dynamic, reader-focused topics
- Generate high-quality HTML summaries for blog publication
- Enable human review via email approval workflow
- Automate WordPress posting after approval
- Monitor quality and detect drift over time

### 1.2 Scope
**Teams Covered:** Bulls, Bears, Cubs, White Sox, Blackhawks, Fire, Sky, Stars, Hounds (all Chicago professional sports)

**News Sources:**
- RSS Feeds: ESPN Chicago, Chicago Tribune, Chicago Sun-Times, Bleacher Report
- APIs: NewsAPI.org (free tier), SerpAPI for Google News
- Web scraping: Team official sites (as needed)

**LLM Providers:** Claude (Anthropic) and Gemini (Google) with easy switching

**Deployment:** Local execution initially, cloud-ready architecture

---

## 2. System Architecture

### 2.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     News Collection Layer                    │
│  (RSS Parsers, API Clients, Web Scrapers)                   │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                   LangChain Agent Core                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ Deduplication│  │Categorization│  │ Summarization│     │
│  │    Tool      │  │    Tool      │  │    Tool      │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                    Output & Review Layer                     │
│  (HTML Generator, Email Service, WordPress API)             │
└─────────────────────────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                   Monitoring & Evaluation                    │
│  (Quality Metrics, Drift Detection, Feedback Loop)          │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Component Details

#### A. News Collection Layer
- **RSS Parser**: Fetches and parses RSS feeds from configured sources
- **API Client**: Interfaces with NewsAPI and SerpAPI
- **Web Scraper**: Fallback for sources without APIs/RSS
- **Deduplication Engine**: Identifies duplicate articles across sources using embeddings

#### B. LangChain Agent Core
- **Agent Orchestrator**: ReAct-style agent that plans and executes workflow
- **Tools**:
  - `fetch_news`: Collects articles from all sources
  - `deduplicate_articles`: Removes duplicates
  - `categorize_articles`: Assigns articles to topics
  - `generate_summary`: Creates HTML summary by topic
  - `evaluate_quality`: Self-assessment of output quality
- **Memory**: Maintains context of previous summaries (last 7 days) to avoid repetition
- **Topic Manager**: Maintains and evolves topic taxonomy

#### C. Output & Review Layer
- **HTML Generator**: Creates structured, styled HTML output
- **Email Service**: Sends review emails with approve/reject links
- **Approval Handler**: Web endpoint that processes approval/rejection
- **WordPress Client**: Posts approved content via REST API

#### D. Monitoring & Evaluation
- **LLM-as-Judge**: Evaluates summary quality, accuracy, coverage
- **Feedback Collector**: Stores human review decisions
- **Drift Detector**: Monitors metric trends, alerts on degradation
- **Weekly Reporter**: Generates drift and quality reports

---

## 3. Features & Requirements

### 3.1 Core Features

#### Feature 1: Multi-Source News Aggregation
**Description:** Collect articles from RSS feeds, APIs, and web scraping
**Requirements:**
- Support for at least 5 RSS feeds
- Integration with NewsAPI.org and SerpAPI
- Configurable time window (default: 24 hours)
- Rate limiting and error handling
- Store raw articles with metadata (source, timestamp, URL, team)

#### Feature 2: Intelligent Deduplication
**Description:** Identify and merge duplicate articles across sources
**Requirements:**
- Use embeddings (e.g., sentence-transformers) for semantic similarity
- Configurable similarity threshold (default: 0.85)
- Preserve all source URLs for deduplicated articles
- Log deduplication decisions for audit

#### Feature 3: Dynamic Topic Categorization
**Description:** Organize articles into reader-friendly topics
**Requirements:**
- Initial topic taxonomy: Game Recaps, Injuries & Health, Roster Moves, Trade Rumors, Playoff Race, Controversies & Drama, Opinion & Analysis, Off-Season News
- LLM-based categorization with confidence scores
- Multi-topic assignment support (articles can belong to multiple topics)
- Monthly topic evolution: analyze patterns and suggest new topics
- Human override capability during review

#### Feature 4: Context-Aware Summarization
**Description:** Generate high-quality HTML summaries by topic
**Requirements:**
- Check memory for articles covered in last 7 days
- Generate topic-level summaries (not article-by-article)
- Include key facts, quotes, and implications
- Cite sources with hyperlinks
- HTML output with semantic structure (headings, lists, links)
- Maintain consistent tone (informative, engaging, neutral)

#### Feature 5: Email Review Workflow
**Description:** Human-in-the-loop approval before publishing
**Requirements:**
- Email contains full HTML preview
- Approve/Reject buttons with unique signed tokens
- Approval triggers WordPress posting
- Rejection archives summary with optional feedback form
- Timeout handling (auto-archive after 24 hours)

#### Feature 6: WordPress Integration
**Description:** Automated posting to WordPress blog
**Requirements:**
- Create draft posts via WordPress REST API
- Include title, content, categories, tags
- Support for featured images (optional)
- Handle API errors gracefully
- Log all posting attempts

#### Feature 7: Quality Monitoring & Drift Detection
**Description:** Continuous evaluation and alerting
**Requirements:**
- Daily quality scoring using LLM-as-judge
- Metrics: accuracy, completeness, readability, source diversity
- Weekly drift reports comparing current vs. baseline performance
- Alert if quality drops below threshold (e.g., 20% degradation)
- Dashboard for viewing historical metrics

### 3.2 Non-Functional Requirements

- **Cost Optimization**: Use cheapest LLM tiers (Claude Haiku, Gemini Flash), batch API calls
- **Reliability**: Retry logic, graceful degradation if sources fail
- **Extensibility**: Easy to add new sources, topics, or LLM providers
- **Security**: API keys in environment variables, signed tokens for approval links
- **Observability**: Structured logging, execution traces

---

## 4. Project Structure

```
chicago-sports-summarizer/
├── README.md
├── STATEMENT_OF_WORK.md
├── requirements.txt
├── .env.example
├── .gitignore
├── config/
│   ├── sources.yaml          # News source configurations
│   ├── topics.yaml            # Topic taxonomy
│   └── llm_config.yaml        # LLM provider settings
├── src/
│   ├── __init__.py
│   ├── main.py                # Entry point for daily run
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── orchestrator.py   # LangChain agent setup
│   │   ├── tools.py           # Agent tools
│   │   └── prompts.py         # Prompt templates
│   ├── collectors/
│   │   ├── __init__.py
│   │   ├── rss_collector.py
│   │   ├── api_collector.py
│   │   └── scraper.py
│   ├── processing/
│   │   ├── __init__.py
│   │   ├── deduplicator.py
│   │   ├── categorizer.py
│   │   └── summarizer.py
│   ├── output/
│   │   ├── __init__.py
│   │   ├── html_generator.py
│   │   ├── email_service.py
│   │   └── wordpress_client.py
│   ├── monitoring/
│   │   ├── __init__.py
│   │   ├── evaluator.py
│   │   ├── drift_detector.py
│   │   └── reporter.py
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── database.py        # SQLite for articles, summaries, metrics
│   │   └── memory.py          # LangChain memory management
│   └── utils/
│       ├── __init__.py
│       ├── llm_factory.py     # LLM provider abstraction
│       └── logger.py
├── web/
│   ├── __init__.py
│   └── approval_handler.py    # Flask app for approval endpoints
├── data/
│   ├── articles.db            # SQLite database
│   ├── summaries/             # Archived summaries
│   └── feedback/              # Human feedback logs
├── tests/
│   ├── __init__.py
│   ├── test_collectors.py
│   ├── test_processing.py
│   └── test_agent.py
└── scripts/
    ├── setup.sh               # Initial setup script
    ├── run_daily.sh           # Daily execution script
    └── generate_report.py     # Manual report generation
```

---

## 5. Technology Stack

### 5.1 Core Dependencies

- **Python**: 3.10+
- **LangChain**: 0.1.0+ (agent framework)
- **LangChain Community**: For tool integrations
- **Anthropic SDK**: Claude API client
- **Google Generative AI**: Gemini API client
- **feedparser**: RSS parsing
- **requests**: HTTP client
- **beautifulsoup4**: Web scraping
- **sentence-transformers**: Embeddings for deduplication
- **SQLite**: Local database
- **Flask**: Approval webhook server
- **Jinja2**: HTML templating
- **python-dotenv**: Environment management
- **pyyaml**: Configuration files
- **schedule**: Task scheduling

### 5.2 Optional/Future Dependencies

- **Redis**: For distributed caching (cloud deployment)
- **PostgreSQL**: Replace SQLite for production
- **Celery**: Distributed task queue
- **Prometheus**: Metrics collection
- **Docker**: Containerization

---

## 6. Development Phases

### Phase 1: Foundation (Week 1-2)
**Deliverables:**
- Project structure setup
- News collection layer (RSS + NewsAPI)
- Basic deduplication
- SQLite database schema
- Configuration management

**Acceptance Criteria:**
- Successfully fetch articles from 5+ sources
- Store articles in database with metadata
- Remove exact duplicates

### Phase 2: Agent Core (Week 3-4)
**Deliverables:**
- LangChain agent with ReAct pattern
- Categorization tool with initial topic taxonomy
- Summarization tool with HTML output
- Memory system for avoiding repetition
- LLM provider abstraction (Claude + Gemini)

**Acceptance Criteria:**
- Agent autonomously processes articles end-to-end
- Summaries are well-structured HTML
- Can switch between Claude and Gemini via config

### Phase 3: Review & Publishing (Week 5)
**Deliverables:**
- Email service with HTML preview
- Flask approval handler with signed tokens
- WordPress REST API client
- Rejection archival system

**Acceptance Criteria:**
- Receive email with approve/reject links
- Approval posts to WordPress as draft
- Rejection archives summary

### Phase 4: Monitoring & Evaluation (Week 6-7)
**Deliverables:**
- LLM-as-judge evaluator
- Quality metrics calculation
- Drift detection algorithm
- Weekly report generator
- Feedback collection system

**Acceptance Criteria:**
- Daily quality scores stored in database
- Weekly reports generated automatically
- Alerts triggered on quality degradation

### Phase 5: Optimization & Testing (Week 8)
**Deliverables:**
- Comprehensive test suite
- Cost optimization (batching, caching)
- Error handling and retry logic
- Documentation and runbooks

**Acceptance Criteria:**
- 80%+ test coverage
- Handles source failures gracefully
- Daily cost < $1 for LLM calls

---

## 7. Running the Agent Locally

### 7.1 Initial Setup

```bash
# Clone repository
cd /Users/kevin/Documents/projects/chicago-sports-summarizer

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Edit .env with your API keys
# ANTHROPIC_API_KEY=your_key
# GOOGLE_API_KEY=your_key
# NEWSAPI_KEY=your_key
# SERPAPI_KEY=your_key
# WORDPRESS_URL=your_blog_url
# WORDPRESS_USERNAME=your_username
# WORDPRESS_APP_PASSWORD=your_app_password
# EMAIL_SMTP_SERVER=smtp.gmail.com
# EMAIL_SMTP_PORT=587
# EMAIL_FROM=your_email
# EMAIL_PASSWORD=your_password
# EMAIL_TO=your_review_email
# APPROVAL_SECRET_KEY=random_secret_key

# Run setup script
bash scripts/setup.sh
```

### 7.2 Daily Execution

**Manual Run:**
```bash
source venv/bin/activate
python src/main.py
```

**Automated Daily Run (cron):**
```bash
# Edit crontab
crontab -e

# Add line for 2 PM daily execution
0 14 * * * cd /Users/kevin/Documents/projects/chicago-sports-summarizer && ./scripts/run_daily.sh
```

**Approval Handler (must be running):**
```bash
# In separate terminal
source venv/bin/activate
python web/approval_handler.py
# Runs on http://localhost:5000
# Use ngrok for public URL: ngrok http 5000
```

### 7.3 Configuration

**Change LLM Provider:**
Edit `config/llm_config.yaml`:
```yaml
primary_provider: "claude"  # or "gemini"
fallback_provider: "gemini"
claude_model: "claude-3-haiku-20240307"
gemini_model: "gemini-1.5-flash"
```

**Adjust Time Window:**
Edit `config/sources.yaml`:
```yaml
collection:
  lookback_hours: 24  # Change as needed
```

**Modify Topics:**
Edit `config/topics.yaml`:
```yaml
topics:
  - name: "Game Recaps"
    description: "Summaries and analysis of recent games"
  - name: "Injuries & Health"
    description: "Player injury reports and recovery updates"
  # Add/remove topics as needed
```

---

## 8. Maintenance & Long-Term Operations

### 8.1 Drift Detection Strategy

**What is Drift?**
Drift occurs when the agent's performance degrades over time due to:
- Changes in news source formats
- LLM model updates
- Shifts in sports news patterns
- Topic taxonomy becoming stale

**Detection Mechanisms:**

1. **Quality Metrics Tracking**
   - Daily LLM-as-judge scores for: accuracy, completeness, readability, source diversity
   - Store in time-series database
   - Calculate 7-day rolling average

2. **Baseline Comparison**
   - Establish baseline during first month (after human feedback)
   - Compare current performance to baseline
   - Alert if metrics drop >20%

3. **Source Health Monitoring**
   - Track article counts per source
   - Alert if source returns 0 articles (broken feed/API)
   - Monitor HTTP error rates

4. **Categorization Drift**
   - Track distribution of articles across topics
   - Alert on sudden shifts (e.g., 50% drop in one topic)
   - Monthly review of uncategorized articles

5. **Human Feedback Analysis**
   - Track approval/rejection rates
   - Analyze rejection reasons
   - Identify patterns in feedback

**Weekly Drift Report Contents:**
- Quality metric trends (charts)
- Source health status
- Topic distribution changes
- Approval rate trends
- Recommended actions

### 8.2 Maintenance Tasks

**Daily (Automated):**
- Run news collection and summarization
- Calculate quality metrics
- Archive outputs
- Check for source failures

**Weekly (Semi-Automated):**
- Review drift report
- Check approval/rejection patterns
- Verify all sources are functioning
- Review uncategorized articles

**Monthly (Manual):**
- Analyze topic taxonomy effectiveness
- Review and update prompts if needed
- Check LLM cost trends
- Update dependencies
- Review and label feedback for evaluation dataset

**Quarterly (Manual):**
- Comprehensive performance review
- Consider topic taxonomy evolution
- Evaluate new news sources
- Review LLM provider pricing/performance
- Update documentation

### 8.3 Common Issues & Resolutions

| Issue | Detection | Resolution |
|-------|-----------|------------|
| Source feed broken | 0 articles from source | Update RSS URL or switch to API |
| LLM quality degradation | Quality score drop | Review prompts, switch model, add examples |
| Duplicate articles increasing | Deduplication metrics | Adjust similarity threshold |
| Topics becoming stale | Low engagement, feedback | Run topic evolution analysis |
| High LLM costs | Cost monitoring | Reduce context size, use cheaper models |
| WordPress posting failures | Error logs | Check API credentials, rate limits |

### 8.4 Scaling Considerations

**When to Move to Cloud:**
- Need for higher reliability (99.9% uptime)
- Multiple daily runs required
- Team collaboration needed
- Local machine unavailable

**Cloud Migration Path:**
1. Containerize with Docker
2. Deploy to AWS ECS/Fargate or Google Cloud Run
3. Replace SQLite with PostgreSQL (RDS/Cloud SQL)
4. Use managed email service (SES, SendGrid)
5. Add Redis for caching
6. Set up CloudWatch/Cloud Monitoring

**Cost Estimates (Cloud):**
- Compute: $10-30/month (serverless)
- Database: $15-25/month (managed PostgreSQL)
- LLM APIs: $20-50/month (depends on volume)
- Other services: $10-20/month
- **Total: ~$55-125/month**

### 8.5 Evaluation Dataset Building

**Phase 1: Bootstrap (Month 1-2)**
- Use LLM-as-judge exclusively
- Collect all human feedback (approve/reject + reasons)
- Manually label 20-30 summaries as "gold standard"

**Phase 2: Dataset Growth (Month 3-6)**
- Label 5-10 summaries per week during review
- Annotate: quality score (1-5), accuracy (1-5), topic correctness
- Build to 100+ labeled examples

**Phase 3: Automated Evaluation (Month 6+)**
- Train lightweight classifier on labeled data
- Use for automated quality prediction
- Continue collecting human feedback for refinement
- Periodically re-evaluate LLM-as-judge against human labels

**Labeling Criteria:**
- **Accuracy**: Are facts correct? Sources cited properly?
- **Completeness**: Are major stories covered?
- **Readability**: Is it engaging and well-structured?
- **Categorization**: Are topics appropriate?
- **Novelty**: Does it avoid repeating previous summaries?

---

## 9. Success Metrics

### 9.1 Performance Metrics

- **Source Coverage**: Articles collected per day (target: 20-50)
- **Deduplication Rate**: % of duplicates removed (target: 10-30%)
- **Categorization Accuracy**: % correctly categorized (target: >85%)
- **Summary Quality Score**: LLM-as-judge rating (target: >4/5)
- **Approval Rate**: % of summaries approved (target: >80%)
- **Processing Time**: End-to-end execution (target: <10 minutes)
- **Cost per Summary**: LLM API costs (target: <$0.50)

### 9.2 Business Metrics

- **Blog Engagement**: Views, time on page, shares (track in WordPress)
- **Posting Consistency**: Summaries published per week (target: 7/7)
- **Time Saved**: Hours saved vs. manual curation (estimate: 2-3 hrs/day)

---

## 10. Risks & Mitigations

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| News source API changes | High | Medium | Monitor multiple sources, fallback scraping |
| LLM quality degradation | High | Low | Multi-provider support, prompt versioning |
| WordPress API changes | Medium | Low | Version pinning, error handling |
| High LLM costs | Medium | Medium | Cost monitoring, usage caps, cheaper models |
| Approval email not received | Medium | Low | Logging, retry logic, backup notification |
| Topic taxonomy becomes stale | Medium | High | Monthly review, evolution mechanism |
| Local machine downtime | High | Medium | Cloud migration plan, monitoring |

---

## 11. Future Enhancements

**Phase 2 Features (Post-MVP):**
- Multi-language support (Spanish for broader Chicago audience)
- Image generation for featured images (DALL-E, Midjourney)
- Social media posting (Twitter/X, Facebook)
- Reader feedback integration (comments analysis)
- Personalized summaries (team-specific versions)
- Voice summary generation (podcast format)
- Real-time updates during games
- Sentiment analysis and trend detection
- Integration with sports statistics APIs
- Mobile app for review workflow

---

## 12. Questions & Assumptions

### Assumptions Made:
1. You have a WordPress site with REST API enabled
2. You can run a local Flask server for approval handling (or use ngrok)
3. Email provider allows SMTP access (Gmail, Outlook, etc.)
4. You're comfortable with command-line tools and Python
5. Initial budget: <$100/month for APIs
6. You'll dedicate 2-4 hours/week for monitoring and maintenance

### Open Questions:
1. Do you want to include minor league or college sports (e.g., Northwestern, DePaul)?
2. Should the agent handle breaking news differently (immediate alerts)?
3. Do you want analytics on which topics get most engagement?
4. Should there be a public API for the summaries?

---

## 13. Next Steps

1. **Review this SOW** - Confirm alignment with your vision
2. **Set up accounts** - NewsAPI, SerpAPI, Anthropic/Google, WordPress API
3. **Begin Phase 1** - Foundation development
4. **Weekly check-ins** - Review progress and adjust priorities
5. **Iterate based on feedback** - Refine after first few runs

---

## Appendix A: Example Workflow

**Daily Execution Flow:**

1. **9:00 AM** - Cron triggers `run_daily.sh`
2. **9:00-9:05 AM** - Collect articles from all sources (20-50 articles)
3. **9:05-9:06 AM** - Deduplicate articles (reduce to 15-35 unique)
4. **9:06-9:08 AM** - Categorize articles into topics
5. **9:08-9:10 AM** - Generate summary with context check
6. **9:10-9:11 AM** - Evaluate quality (LLM-as-judge)
7. **9:11 AM** - Send review email
8. **2:00 PM** - You review and click "Approve"
9. **2:00 PM** - WordPress draft created automatically
10. **2:05 PM** - You publish from WordPress dashboard

**Weekly Reporting Flow:**

1. **Sunday 8:00 PM** - Generate drift report
2. **Sunday 8:05 PM** - Email report sent to you
3. **Monday morning** - Review report, take action if needed

---

## Appendix B: Sample Configurations

**sources.yaml:**
```yaml
rss_feeds:
  - name: "ESPN Chicago"
    url: "https://www.espn.com/espn/rss/chicago/news"
    teams: ["bulls", "bears", "cubs", "white_sox", "blackhawks"]
  - name: "Chicago Tribune Sports"
    url: "https://www.chicagotribune.com/sports/rss/"
    teams: ["all"]

apis:
  newsapi:
    enabled: true
    query: "Chicago Bulls OR Chicago Bears OR Chicago Cubs OR Chicago White Sox OR Chicago Blackhawks"
    language: "en"
  serpapi:
    enabled: true
    query: "Chicago sports news"

collection:
  lookback_hours: 24
  max_articles: 100
```

**topics.yaml:**
```yaml
topics:
  - name: "Game Recaps"
    description: "Summaries and analysis of recent games, scores, and standout performances"
    keywords: ["game", "score", "win", "loss", "recap", "highlights"]
  
  - name: "Injuries & Health"
    description: "Player injury reports, recovery updates, and health status"
    keywords: ["injury", "injured", "out", "questionable", "return", "health"]
  
  - name: "Roster Moves"
    description: "Signings, releases, call-ups, and roster changes"
    keywords: ["signed", "released", "waived", "roster", "call-up"]
  
  - name: "Trade Rumors"
    description: "Trade speculation, rumors, and deadline news"
    keywords: ["trade", "rumor", "deadline", "speculation", "deal"]
  
  - name: "Playoff Race"
    description: "Standings, playoff implications, and postseason outlook"
    keywords: ["playoff", "standings", "race", "postseason", "clinch"]
  
  - name: "Controversies & Drama"
    description: "Off-field issues, disputes, and controversial moments"
    keywords: ["controversy", "dispute", "drama", "suspension", "fine"]
  
  - name: "Opinion & Analysis"
    description: "Expert opinions, analysis pieces, and commentary"
    keywords: ["opinion", "analysis", "column", "perspective", "take"]
  
  - name: "Off-Season News"
    description: "Draft, free agency, and off-season developments"
    keywords: ["draft", "free agency", "off-season", "prospect"]

evolution:
  enabled: true
  review_frequency_days: 30
  min_articles_for_new_topic: 10
```

---

**Document Version:** 1.0  
**Last Updated:** 2024  
**Author:** AI Assistant  
**Status:** Draft - Awaiting Approval
