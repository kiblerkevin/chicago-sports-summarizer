#!/usr/bin/env python3
"""
Chicago Sports Summarizer - Main Entry Point
Phase 1: News collection, deduplication, and storage
Phase 2: LangChain agent, categorization, summarization, evaluation (fully async)
"""

import asyncio
import os
from dotenv import load_dotenv
from datetime import datetime
from utils.logger import setup_logger
from utils.llm_factory import get_llm
from storage.database import init_db, get_session, Article, Summary, QualityMetric
from storage.memory import SummaryMemory
from collectors.rss_collector import RSSCollector
from collectors.api_collector import APICollector
from processing.deduplicator import Deduplicator
from processing.categorizer import Categorizer
from processing.summarizer import Summarizer
from agent.tools import make_tools
from agent.orchestrator import AgentOrchestrator

load_dotenv()
logger = setup_logger('main')


def collect_all_articles():
    """Collect articles from all sources and return combined list"""
    rss_articles = RSSCollector().collect()
    api_articles = APICollector().collect()
    return rss_articles + api_articles


def store_articles(session, articles: list) -> int:
    """Persist unique articles to the database, return count stored"""
    stored = 0
    for data in articles:
        try:
            if session.query(Article).filter_by(url=data['url']).first():
                continue
            session.add(Article(
                title=data['title'],
                url=data['url'],
                source=data['source'],
                content=data['content'],
                published_at=data['published_at'],
                team=data.get('team', 'Unknown'),
                embedding=data.get('embedding'),
                is_duplicate=data.get('is_duplicate', False),
                duplicate_of=data.get('duplicate_of')
            ))
            stored += 1
        except Exception as e:
            logger.error(f"Error storing article: {e}")
    session.commit()
    return stored


def store_summary(session, html: str, articles: list, scores: dict) -> Summary:
    """Persist generated summary and quality metrics to the database"""
    article_urls = ','.join(a['url'] for a in articles)

    summary = Summary(
        html_content=html,
        article_count=len(articles),
        status='pending',
        article_urls=article_urls
    )
    session.add(summary)
    session.flush()  # Get summary.id before adding metrics

    metric = QualityMetric(
        summary_id=summary.id,
        accuracy_score=scores.get('accuracy'),
        completeness_score=scores.get('completeness'),
        readability_score=scores.get('readability'),
        source_diversity_score=scores.get('source_diversity'),
        overall_score=scores.get('overall'),
        evaluator_model=os.getenv('LLM_PROVIDER', 'claude')
    )
    session.add(metric)
    session.commit()
    return summary


async def main():
    logger.info("=" * 80)
    logger.info("Chicago Sports Summarizer - Starting")
    logger.info(f"Execution time: {datetime.now()}")
    logger.info("=" * 80)

    engine = init_db()
    session = get_session(engine)

    try:
        # ── Phase 1: Collection ───────────────────────────────────────────────
        logger.info("Phase 1: Collecting articles...")
        deduplicator = Deduplicator()
        memory = SummaryMemory(engine)

        raw_articles = collect_all_articles()
        logger.info(f"Collected {len(raw_articles)} raw articles")

        unique_articles = deduplicator.deduplicate(raw_articles)
        stored_count = store_articles(session, unique_articles)
        logger.info(f"Stored {stored_count} new articles")

        # ── Phase 2: Agent Pipeline (Async) ───────────────────────────────────
        logger.info("Phase 2: Running agent pipeline (async)...")
        llm = get_llm()
        categorizer = Categorizer(llm)
        summarizer = Summarizer(llm)

        tools, state = make_tools(
            collector_fn=collect_all_articles,
            deduplicator=deduplicator,
            categorizer=categorizer,
            summarizer=summarizer,
            memory=memory
        )

        orchestrator = AgentOrchestrator(llm, tools)
        await orchestrator.run()

        html_summary = state.get('html_summary', '')
        quality_scores = state.get('quality_scores', {})
        articles_used = state.get('articles', [])

        if not html_summary:
            logger.warning("No summary generated. Exiting.")
            return

        summary = store_summary(session, html_summary, articles_used, quality_scores)
        logger.info(f"Summary stored with ID {summary.id} (status: pending)")
        logger.info(f"Quality score: {quality_scores.get('overall', 'N/A')}/5.0")

        logger.info("=" * 80)
        logger.info("Execution completed successfully")
        logger.info("=" * 80)

    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        raise
    finally:
        session.close()


if __name__ == '__main__':
    asyncio.run(main())
