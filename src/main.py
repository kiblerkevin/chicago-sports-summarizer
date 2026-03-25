#!/usr/bin/env python3
"""
Chicago Sports Summarizer - Main Entry Point
Phases 1-8: Collection → Agent Pipeline → Observability Framework

Phase 1-3: News collection, processing, and LangSmith foundation/agent/tool tracing
Phase 4-8: Feedback loops, custom metrics, error tracing, batch tracking, documentation
"""

import asyncio
import time
import os
from dotenv import load_dotenv
from datetime import datetime
from utils.logger import setup_logger
from utils.llm_factory import get_llm
from utils.observability import (
    observability_context, get_observability_info, ErrorTracer
)
from config.observability_config import config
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
    """Main entry point with Phases 1-8 observability integration."""
    logger.info("=" * 80)
    logger.info("Chicago Sports Summarizer - Starting (Phases 1-8)")
    logger.info(f"Execution time: {datetime.now()}")
    logger.info(f"Environment: {config.environment.value}")
    logger.info(f"Observability config: {get_observability_info()}")
    logger.info("=" * 80)

    engine = init_db()
    session = get_session(engine)
    error_tracer = ErrorTracer()

    # ══════════════════════════════════════════════════════════════════════════
    # Unified Observability Context (Phases 1-8)
    # ══════════════════════════════════════════════════════════════════════════
    with observability_context("daily_sports_summary") as obs:
        try:
            # ── Phase 1: Collection ───────────────────────────────────────────
            logger.info("Phase 1: Collecting articles...")
            phase_start = time.time()
            
            deduplicator = Deduplicator()
            memory = SummaryMemory(engine)

            raw_articles = collect_all_articles()
            logger.info(f"Collected {len(raw_articles)} raw articles")
            
            # Phase 5: Track source diversity
            for article in raw_articles:
                obs.run_metrics.record_article_source(article.get('source', 'unknown'))

            unique_articles = deduplicator.deduplicate(raw_articles)
            stored_count = store_articles(session, unique_articles)
            logger.info(f"Stored {stored_count} new articles")
            
            phase_duration = time.time() - phase_start
            obs.run_metrics.record_execution_time("collection", phase_duration)

            # ── Phase 2: Agent Pipeline (Async) ───────────────────────────────
            logger.info("Phase 2: Running agent pipeline (async)...")
            phase_start = time.time()
            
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

            phase_duration = time.time() - phase_start
            obs.run_metrics.record_execution_time("agent_pipeline", phase_duration)

            # ── Phase 3-4: Store Summary & Record Evaluation (Feedback Loops) ───
            logger.info("Phase 3-4: Storing summary with quality metrics...")
            phase_start = time.time()
            
            summary = store_summary(session, html_summary, articles_used, quality_scores)
            logger.info(f"Summary stored with ID {summary.id} (status: pending)")
            
            # Phase 4: Log evaluation scores as feedback metrics
            obs.feedback_metrics.add_evaluation_result(
                quality_score=quality_scores.get('accuracy', 0.0) / 5.0,  # Normalize 0-5 to 0-1
                relevance_score=quality_scores.get('completeness', 0.0) / 5.0,
                coverage_score=quality_scores.get('source_diversity', 0.0) / 5.0,
                comment=f"Evaluated {len(articles_used)} articles"
            )
            
            phase_duration = time.time() - phase_start
            obs.run_metrics.record_execution_time("storage_and_evaluation", phase_duration)

            # ── Phase 5: Track Custom Business Metrics ──────────────────────────
            logger.info("Phase 5: Recording custom metrics...")
            for article in articles_used:
                obs.run_metrics.record_category(article.get('category', 'unknown'))
            
            obs.run_metrics.record_summary_metrics(
                num_articles=len(articles_used),
                summary_length=len(html_summary),
                avg_summary_quality=quality_scores.get('overall', 0.0) / 5.0
            )

            # ── Phase 6: Error Handling (demonstrated via safe execution) ────────
            logger.info("Phase 6: Finalizing with error handling...")
            # All errors caught and traced via @contextmanager in observability_context
            obs.error_tracer.safe_execute(
                lambda: logger.debug(f"Finalization check passed"),
                obs.run_id,
                "post_processing"
            )

            # ── Phase 7: Batch Operations ───────────────────────────────────────
            logger.info("Phase 7: Creating batch operation tracking...")
            obs.batch_tracker.set_batch_metadata("summary_id", summary.id)
            obs.batch_tracker.set_batch_metadata("article_count", len(articles_used))
            obs.batch_tracker.set_batch_metadata("execution_timestamp", datetime.now().isoformat())
            obs.batch_tracker.add_batch_tag("daily_run")
            obs.batch_tracker.add_batch_tag(config.environment.value)

            # ── Phase 8: Finalize & Log Dashboard Info ──────────────────────────
            logger.info("Phase 8: Finalizing observability context...")
            metrics_summary = obs.finalize()

            logger.info("=" * 80)
            logger.info("Quality Metrics:")
            logger.info(f"  Accuracy:        {quality_scores.get('accuracy', 'N/A')}/5.0")
            logger.info(f"  Completeness:    {quality_scores.get('completeness', 'N/A')}/5.0")
            logger.info(f"  Readability:     {quality_scores.get('readability', 'N/A')}/5.0")
            logger.info(f"  Source Diversity:{quality_scores.get('source_diversity', 'N/A')}/5.0")
            logger.info(f"  Overall:         {quality_scores.get('overall', 'N/A')}/5.0")
            logger.info("=" * 80)
            logger.info("Observability Metrics:")
            logger.info(f"  Run ID:          {obs.run_id}")
            logger.info(f"  Article Sources: {obs.run_metrics.metrics.get('source_counts', {})}")
            logger.info(f"  Categories:      {obs.run_metrics.metrics.get('category_counts', {})}")
            logger.info(f"  Feedback Count:  {len(obs.feedback_metrics.metrics)}")
            logger.info(f"  Batch ID:        {obs.batch_tracker.batch_id}")
            logger.info("=" * 80)

            logger.info("Execution completed successfully (Phases 1-8)")
            logger.info("=" * 80)

        except Exception as e:
            logger.error(f"Fatal error: {e}", exc_info=True)
            error_tracer.trace_error(
                e,
                obs.run_id,
                "main_execution_error"
            )
            raise
        finally:
            session.close()


if __name__ == '__main__':
    asyncio.run(main())
