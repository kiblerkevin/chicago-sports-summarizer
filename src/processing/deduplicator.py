from sentence_transformers import SentenceTransformer
import numpy as np
from typing import List, Dict
import yaml
import json
from utils.logger import setup_logger

logger = setup_logger(__name__)

class Deduplicator:
    def __init__(self, config_path='config/llm_config.yaml'):
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        # Support missing `embeddings` config by falling back to a sensible default
        emb_model = None
        if isinstance(config, dict):
            emb_model = config.get('embeddings', {}).get('model')

        if not emb_model:
            emb_model = 'all-MiniLM-L6-v2'
            logger.warning(f"No embeddings model specified in {config_path}; falling back to {emb_model}")

        self.model = SentenceTransformer(emb_model)
        self.threshold = config.get('deduplication', {}).get('similarity_threshold', 0.85)
        logger.info(f"Loaded embedding model: {emb_model}")
    
    def deduplicate(self, articles: List[Dict]) -> List[Dict]:
        """Deduplicate articles using semantic similarity"""
        if not articles:
            return []
        
        logger.info(f"Deduplicating {len(articles)} articles")
        
        # Generate embeddings
        texts = [f"{a['title']} {a['content']}" for a in articles]
        embeddings = self.model.encode(texts, show_progress_bar=False)
        
        # Store embeddings in articles
        for i, article in enumerate(articles):
            article['embedding'] = json.dumps(embeddings[i].tolist())
        
        # Find duplicates
        unique_articles = []
        duplicate_indices = set()
        
        for i in range(len(articles)):
            if i in duplicate_indices:
                continue
            
            unique_articles.append(articles[i])
            
            # Check similarity with remaining articles
            for j in range(i + 1, len(articles)):
                if j in duplicate_indices:
                    continue
                
                similarity = self._cosine_similarity(embeddings[i], embeddings[j])
                
                if similarity >= self.threshold:
                    duplicate_indices.add(j)
                    articles[j]['is_duplicate'] = True
                    articles[j]['duplicate_of'] = i
                    # Merge URLs
                    if 'duplicate_urls' not in articles[i]:
                        articles[i]['duplicate_urls'] = [articles[i]['url']]
                    articles[i]['duplicate_urls'].append(articles[j]['url'])
        
        logger.info(f"Removed {len(duplicate_indices)} duplicates, {len(unique_articles)} unique articles remain")
        return unique_articles
    
    def _cosine_similarity(self, vec1, vec2):
        """Calculate cosine similarity between two vectors"""
        return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))
