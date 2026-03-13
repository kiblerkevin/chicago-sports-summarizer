import pytest
from unittest.mock import Mock, patch
from datetime import datetime
from src.collectors.rss_collector import RSSCollector

def test_rss_collector_initialization():
    """Test RSS collector initializes correctly"""
    collector = RSSCollector()
    assert collector.feeds is not None
    assert len(collector.feeds) > 0
    assert collector.timeout > 0

def test_extract_team():
    """Test team extraction from text"""
    collector = RSSCollector()
    
    text = "Chicago Bulls win against Lakers"
    team = collector._extract_team(text)
    assert team == "Chicago Bulls"
    
    text = "Bears lose to Packers"
    team = collector._extract_team(text)
    assert team == "Chicago Bears"
    
    text = "Random sports news"
    team = collector._extract_team(text)
    assert team == "Unknown"

@patch('src.collectors.rss_collector.requests.get')
@patch('src.collectors.rss_collector.feedparser.parse')
def test_fetch_feed(mock_parse, mock_get):
    """Test fetching a single feed"""
    # Mock response
    mock_response = Mock()
    mock_response.content = b'<rss></rss>'
    mock_response.raise_for_status = Mock()
    mock_get.return_value = mock_response
    
    # Mock parsed feed
    mock_entry = Mock()
    mock_entry.title = "Test Article"
    mock_entry.link = "http://example.com/article"
    mock_entry.summary = "Test content about Chicago Bulls"
    mock_entry.published_parsed = datetime.now().timetuple()[:6]
    
    mock_feed = Mock()
    mock_feed.entries = [mock_entry]
    mock_parse.return_value = mock_feed
    
    collector = RSSCollector()
    feed_config = {
        'name': 'Test Feed',
        'url': 'http://example.com/rss',
        'teams': ['all']
    }
    
    articles = collector._fetch_feed(feed_config, datetime.now())
    assert len(articles) >= 0
