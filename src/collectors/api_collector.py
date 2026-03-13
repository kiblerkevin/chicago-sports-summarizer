import requests
import os
from datetime import datetime, timedelta
from typing import List, Dict
import yaml
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class APICollector:
    def __init__(self, config_path='config/sources.yaml'):
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        self.newsapi_key = os.getenv('NEWSAPI_KEY')
        self.serpapi_key = os.getenv('SERPAPI_KEY')
        self.timeout = self.config['collection']['timeout_seconds']
        self.lookback_hours = self.config['collection']['lookback_hours']
    
    def collect(self) -> List[Dict]:
        """Collect articles from all enabled APIs"""
        all_articles = []
        
        if self.config['apis']['newsapi'].get('enabled') and self.newsapi_key:
            articles = self._fetch_newsapi()
            all_articles.extend(articles)
        
        if self.config['apis']['serpapi'].get('enabled') and self.serpapi_key:
            articles = self._fetch_serpapi()
            all_articles.extend(articles)
        
        logger.info(f"Total articles collected from APIs: {len(all_articles)}")
        return all_articles
    
    def _fetch_newsapi(self) -> List[Dict]:
        """Fetch articles from NewsAPI"""
        articles = []
        config = self.config['apis']['newsapi']
        
        try:
            from_date = (datetime.now() - timedelta(hours=self.lookback_hours)).isoformat()
            
            url = 'https://newsapi.org/v2/everything'
            params = {
                'q': config['query'],
                'language': config['language'],
                'sortBy': config['sort_by'],
                'pageSize': config['page_size'],
                'from': from_date,
                'apiKey': self.newsapi_key
            }
            
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            for item in data.get('articles', []):
                article = self._parse_newsapi_article(item)
                if article:
                    articles.append(article)
            
            logger.info(f"Collected {len(articles)} articles from NewsAPI")
        
        except Exception as e:
            logger.error(f"Error fetching NewsAPI: {str(e)}")
        
        return articles
    
    def _parse_newsapi_article(self, item: Dict) -> Dict:
        """Parse NewsAPI article"""
        if not item.get('content') or item.get('content') == '[Removed]':
            content = item.get('description', '')
        else:
            content = item.get('content', '')
        
        if not content:
            return None
        
        team = self._extract_team(item.get('title', '') + ' ' + content)
        
        return {
            'title': item.get('title', ''),
            'url': item.get('url', ''),
            'source': item.get('source', {}).get('name', 'NewsAPI'),
            'content': content,
            'published_at': datetime.fromisoformat(item['publishedAt'].replace('Z', '+00:00')),
            'team': team
        }
    
    def _fetch_serpapi(self) -> List[Dict]:
        """Fetch articles from SerpAPI (Google News)"""
        articles = []
        config = self.config['apis']['serpapi']
        
        try:
            url = 'https://serpapi.com/search'
            params = {
                'engine': 'google_news',
                'q': config['query'],
                'api_key': self.serpapi_key,
                'num': config['num_results']
            }
            
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            for item in data.get('news_results', []):
                article = self._parse_serpapi_article(item)
                if article:
                    articles.append(article)
            
            logger.info(f"Collected {len(articles)} articles from SerpAPI")
        
        except Exception as e:
            logger.error(f"Error fetching SerpAPI: {str(e)}")
        
        return articles
    
    def _parse_serpapi_article(self, item: Dict) -> Dict:
        """Parse SerpAPI article"""
        content = item.get('snippet', '')
        if not content:
            return None
        
        team = self._extract_team(item.get('title', '') + ' ' + content)
        
        return {
            'title': item.get('title', ''),
            'url': item.get('link', ''),
            'source': item.get('source', 'Google News'),
            'content': content,
            'published_at': datetime.now(),  # SerpAPI doesn't always provide dates
            'team': team
        }
    
    def _extract_team(self, text: str) -> str:
        """Extract team name from text"""
        text_lower = text.lower()
        
        for team_config in self.config['teams']:
            for keyword in team_config['keywords']:
                if keyword.lower() in text_lower:
                    return team_config['name']
        
        return 'Unknown'
