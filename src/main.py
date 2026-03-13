#!/usr/bin/env python3
"""
Chicago Sports Summarizer - Main Entry Point
Phase 1: News collection, deduplication, and storage
"""

import os
from dotenv import load_dotenv
from datetime import datetime
from src.utils.logger import setup_logger
from src.storage.database import init_db, get_session, Article
from src.collectors.rss_collector import RSSCollector
from src.collectors.api_collector import APICollector
from src.processing.deduplicator import Deduplicator

# Load environment variables
load_dotenv()

logger = setup_logger('main')

def main():
    """Main execution flow"""
    logger.info("=" * 80)
    logger.info("Chicago Sports Summarizer - Starting")
    logger.info(f"Execution time: {datetime.now()}")
    logger.info("=" * 80)
    
    try:
        # Initialize database
        logger.info("Initializing database...")
        engine = init_db()
        session = get_session(engine)
        
        # Collect articles from RSS feeds
        logger.info("Collecting articles from RSS feeds...")
        rss_collector = RSSCollector()
        rss_articles = rss_collector.collect()
        
        # Collect articles from APIs
        logger.info("Collecting articles from APIs...")
        api_collector = APICollector()
        api_articles = api_collector.collect()
        
        # Combine all articles
        all_articles = rss_articles + api_articles
        logger.info(f"Total articles collected: {len(all_articles)}")
        
        if not all_articles:
            logger.warning("No articles collected. Exiting.")
            return
        
        # Deduplicate articles
        logger.info("Deduplicating articles...")
        deduplicator = Deduplicator()
        unique_articles = deduplicator.deduplicate(all_articles)
        
        # Store articles in database
        logger.info("Storing articles in database...")
        stored_count = 0
        for article_data in unique_articles:
            try:
                # Check if article already exists
                existing = session.query(Article).filter_by(url=article_data['url']).first()
                if existing:
                    logger.debug(f"Article already exists: {article_data['title']}")
                    continue
                
                article = Article(
                    title=article_data['title'],
                    url=article_data['url'],
                    source=article_data['source'],
                    content=article_data['content'],
                    published_at=article_data['published_at'],
                    team=article_data.get('team', 'Unknown'),
                    embedding=article_data.get('embedding'),
                    is_duplicate=article_data.get('is_duplicate', False),
                    duplicate_of=article_data.get('duplicate_of')
                )
                session.add(article)
                stored_count += 1
            except Exception as e:
                logger.error(f"Error storing article: {str(e)}")
                continue
        
        session.commit()
        logger.info(f"Stored {stored_count} new articles in database")
        
        # Summary statistics
        total_articles = session.query(Article).count()
        logger.info(f"Total articles in database: {total_articles}")
        
        logger.info("=" * 80)
        logger.info("Phase 1 execution completed successfully")
        logger.info("=" * 80)
        
    except Exception as e:
        logger.error(f"Error in main execution: {str(e)}", exc_info=True)
        raise
    finally:
        if 'session' in locals():
            session.close()

if __name__ == '__main__':
    main()
