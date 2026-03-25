import feedparser
import requests
from datetime import datetime, timedelta
from typing import List, Dict
import yaml
from utils.logger import setup_logger

logger = setup_logger(__name__)

class RSSCollector:
    def __init__(self, config_path='config/sources.yaml'):
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        self.feeds = [f for f in self.config['rss_feeds'] if f.get('enabled', True)]
        self.timeout = self.config['collection']['timeout_seconds']
        self.lookback_hours = self.config['collection']['lookback_hours']
    
    def collect(self) -> List[Dict]:
        """Collect articles from all RSS feeds"""
        all_articles = []
        cutoff_time = datetime.now() - timedelta(hours=self.lookback_hours)
        
        for feed_config in self.feeds:
            try:
                articles = self._fetch_feed(feed_config, cutoff_time)
                all_articles.extend(articles)
                logger.info(f"Collected {len(articles)} articles from {feed_config['name']}")
            except Exception as e:
                logger.error(f"Error fetching {feed_config['name']}: {str(e)}")
        
        logger.info(f"Total articles collected from RSS: {len(all_articles)}")
        return all_articles
    
    def _fetch_feed(self, feed_config: Dict, cutoff_time: datetime) -> List[Dict]:
        """Fetch and parse a single RSS feed"""
        articles = []
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        }

        try:
            response = requests.get(feed_config['url'], headers=headers, timeout=self.timeout)
            response.raise_for_status()
            feed = feedparser.parse(response.content)
            
            for entry in feed.entries:
                try:
                    published = self._parse_date(entry)
                    if published and published >= cutoff_time:
                        article = self._parse_entry(entry, feed_config)
                        if article:
                            articles.append(article)
                except Exception as e:
                    logger.warning(f"Error parsing entry: {str(e)}")
                    continue
        
        except Exception as e:
            logger.error(f"Error fetching feed {feed_config['url']}: {str(e)}")
        
        return articles
    
    def _parse_entry(self, entry, feed_config: Dict) -> Dict:
        """Parse RSS entry into article dict"""
        content = ''
        if hasattr(entry, 'content'):
            content = entry.content[0].value
        elif hasattr(entry, 'summary'):
            content = entry.summary
        elif hasattr(entry, 'description'):
            content = entry.description
        
        if not content:
            return None
        
        # Extract team from content/title
        team = self._extract_team(entry.title + ' ' + content)
        
        return {
            'title': entry.title,
            'url': entry.link,
            'source': feed_config['name'],
            'content': content,
            'published_at': self._parse_date(entry),
            'team': team
        }
    
    def _parse_date(self, entry) -> datetime:
        """Parse publication date from entry"""
        if hasattr(entry, 'published_parsed') and entry.published_parsed:
            return datetime(*entry.published_parsed[:6])
        elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
            return datetime(*entry.updated_parsed[:6])
        return datetime.now()
    
    def _extract_team(self, text: str) -> str:
        """Extract team name from text"""
        text_lower = text.lower()
        
        for team_config in self.config['teams']:
            for keyword in team_config['keywords']:
                if keyword.lower() in text_lower:
                    return team_config['name']
        
        return 'Unknown'
