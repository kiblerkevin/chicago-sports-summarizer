from datetime import datetime, timedelta
from typing import List, Dict
import yaml
from src.storage.database import get_session, Article, Summary
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class SummaryMemory:
    """Tracks articles covered in recent summaries to avoid repetition"""

    def __init__(self, engine, config_path='config/llm_config.yaml'):
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        self.engine = engine
        self.lookback_days = config['summarization']['memory_lookback_days']

    def get_recent_urls(self) -> set:
        """Return URLs of articles already covered in recent approved summaries"""
        session = get_session(self.engine)
        try:
            cutoff = datetime.utcnow() - timedelta(days=self.lookback_days)
            recent_summaries = (
                session.query(Summary)
                .filter(Summary.status.in_(['approved', 'posted']))
                .filter(Summary.created_at >= cutoff)
                .all()
            )

            covered_urls = set()
            for summary in recent_summaries:
                # Extract URLs from stored article_urls field
                if summary.article_urls:
                    for url in summary.article_urls.split(','):
                        covered_urls.add(url.strip())

            logger.info(f"Memory: {len(covered_urls)} URLs covered in last {self.lookback_days} days")
            return covered_urls
        finally:
            session.close()

    def filter_new_articles(self, articles: List[Dict]) -> List[Dict]:
        """Remove articles already covered in recent summaries"""
        covered_urls = self.get_recent_urls()
        if not covered_urls:
            return articles

        new_articles = [a for a in articles if a['url'] not in covered_urls]
        skipped = len(articles) - len(new_articles)
        if skipped:
            logger.info(f"Memory filtered {skipped} previously covered articles")
        return new_articles
