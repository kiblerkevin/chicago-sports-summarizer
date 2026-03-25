import json
import yaml
from typing import List, Dict
from agent.prompts import CATEGORIZE_PROMPT
from utils.logger import setup_logger
from utils.async_chain import AsyncChain

logger = setup_logger(__name__)

class Categorizer:
    def __init__(self, llm, config_path='config/topics.yaml'):
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        self.llm = llm
        self.topics = config['topics']
        self.topic_names = [t['name'] for t in self.topics]
        # Build a chain and wrap it for async invocation
        chain = CATEGORIZE_PROMPT | self.llm
        self.chain = AsyncChain(chain)

    async def categorize(self, articles: List[Dict]) -> List[Dict]:
        """Assign topics to each article using the LLM"""
        logger.info(f"Categorizing {len(articles)} articles")
        topics_str = '\n'.join(
            f"- {t['name']}: {t['description']}" for t in self.topics
        )

        for article in articles:
            try:
                result = await self.chain.invoke({
                    'topics': topics_str,
                    'title': article['title'],
                    'content': article['content'][:1000]  # Limit context to save tokens
                })
                parsed = self._parse_response(result.content)
                article['topics'] = parsed.get('topics', [])
                article['categorization_confidence'] = parsed.get('confidence', 0.0)
            except Exception as e:
                logger.error(f"Error categorizing article '{article['title']}': {e}")
                article['topics'] = []
                article['categorization_confidence'] = 0.0

        logger.info("Categorization complete")
        return articles

    def group_by_topic(self, articles: List[Dict]) -> Dict[str, List[Dict]]:
        """Group articles by their assigned topics"""
        grouped = {name: [] for name in self.topic_names}

        for article in articles:
            for topic in article.get('topics', []):
                if topic in grouped:
                    grouped[topic].append(article)

        # Remove empty topics
        return {k: v for k, v in grouped.items() if v}

    def _parse_response(self, content: str) -> dict:
        """Parse JSON from LLM response, stripping markdown fences if present"""
        content = content.strip()
        if content.startswith('```'):
            content = content.split('```')[1]
            if content.startswith('json'):
                content = content[4:]
        return json.loads(content.strip())
