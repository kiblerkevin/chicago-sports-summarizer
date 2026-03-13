import pytest
from src.processing.deduplicator import Deduplicator

def test_deduplicator_initialization():
    """Test deduplicator initializes correctly"""
    dedup = Deduplicator()
    assert dedup.model is not None
    assert 0 < dedup.threshold < 1

def test_deduplicate_empty_list():
    """Test deduplication with empty list"""
    dedup = Deduplicator()
    result = dedup.deduplicate([])
    assert result == []

def test_deduplicate_single_article():
    """Test deduplication with single article"""
    dedup = Deduplicator()
    articles = [{
        'title': 'Test Article',
        'content': 'Test content',
        'url': 'http://example.com'
    }]
    result = dedup.deduplicate(articles)
    assert len(result) == 1

def test_deduplicate_identical_articles():
    """Test deduplication with identical articles"""
    dedup = Deduplicator()
    articles = [
        {
            'title': 'Bulls win championship',
            'content': 'The Chicago Bulls won the championship game yesterday',
            'url': 'http://example.com/1'
        },
        {
            'title': 'Bulls win championship',
            'content': 'The Chicago Bulls won the championship game yesterday',
            'url': 'http://example.com/2'
        }
    ]
    result = dedup.deduplicate(articles)
    assert len(result) == 1
    assert 'duplicate_urls' in result[0]

def test_deduplicate_different_articles():
    """Test deduplication with different articles"""
    dedup = Deduplicator()
    articles = [
        {
            'title': 'Bulls win game',
            'content': 'The Chicago Bulls won their game',
            'url': 'http://example.com/1'
        },
        {
            'title': 'Bears lose game',
            'content': 'The Chicago Bears lost their game',
            'url': 'http://example.com/2'
        }
    ]
    result = dedup.deduplicate(articles)
    assert len(result) == 2

def test_cosine_similarity():
    """Test cosine similarity calculation"""
    import numpy as np
    dedup = Deduplicator()
    
    vec1 = np.array([1, 0, 0])
    vec2 = np.array([1, 0, 0])
    similarity = dedup._cosine_similarity(vec1, vec2)
    assert abs(similarity - 1.0) < 0.001
    
    vec1 = np.array([1, 0, 0])
    vec2 = np.array([0, 1, 0])
    similarity = dedup._cosine_similarity(vec1, vec2)
    assert abs(similarity - 0.0) < 0.001
