import json
from datetime import datetime
from typing import Dict, List
import yaml
from agent.prompts import SUMMARIZE_TOPIC_PROMPT, SUMMARIZE_FULL_PROMPT, EVALUATE_PROMPT, VOICE_INSTRUCTIONS
from utils.logger import setup_logger
from utils.async_chain import AsyncChain

logger = setup_logger(__name__)

class Summarizer:
    def __init__(self, llm, config_path='config/llm_config.yaml'):
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        self.llm = llm
        self.max_articles = config['summarization']['max_context_articles']
        # Wrap chains for async invocation
        self.topic_chain = AsyncChain(SUMMARIZE_TOPIC_PROMPT | self.llm)
        self.full_chain = AsyncChain(SUMMARIZE_FULL_PROMPT | self.llm)
        self.eval_chain = AsyncChain(EVALUATE_PROMPT | self.llm)

    async def summarize(self, grouped_articles: Dict[str, List[Dict]], recent_context: str = '') -> str:
        """Generate full HTML summary from grouped articles"""
        topic_summaries = []

        for topic_name, articles in grouped_articles.items():
            logger.info(f"Summarizing topic: {topic_name} ({len(articles)} articles)")
            try:
                summary_html = await self._summarize_topic(topic_name, articles, recent_context)
                topic_summaries.append({
                    'topic': topic_name,
                    'html': summary_html,
                    'article_count': len(articles)
                })
            except Exception as e:
                logger.error(f"Error summarizing topic '{topic_name}': {e}")

        if not topic_summaries:
            return ''

        # Combine into full post
        combined = '\n\n'.join(
            f"<h2>{ts['topic']}</h2>\n{ts['html']}" for ts in topic_summaries
        )

        result = await self.full_chain.invoke({
            'date': datetime.now().strftime('%B %d, %Y'),
            'topic_summaries': combined,
            'voice_instructions': VOICE_INSTRUCTIONS
        })

        logger.info("Full summary generated")
        return result.content

    def evaluate(self, html_summary: str, articles: List[Dict]) -> Dict:
        """Score summary quality using LLM-as-judge"""
        articles_text = '\n'.join(
            f"- [{a['source']}] {a['title']}: {a['content'][:300]}"
            for a in articles[:20]  # Limit to save tokens
        )

        result_coro = self.eval_chain.invoke({
            'summary': html_summary[:3000],
            'articles': articles_text
        })

        try:
            # This must be called from an async context; return the coroutine
            # and let the caller handle it with await
            import asyncio
            try:
                loop = asyncio.get_running_loop()
                # We're in an async context, so we can't use asyncio.run()
                # Instead, create a task (the caller should handle this)
                return loop.create_task(self._evaluate_coro(result_coro))
            except RuntimeError:
                # No running loop, safe to use asyncio.run()
                return asyncio.run(self._evaluate_coro(result_coro))
        except Exception as e:
            logger.error(f"Error evaluating summary: {e}")
            return {'accuracy': 0, 'completeness': 0, 'readability': 0,
                    'source_diversity': 0, 'overall': 0, 'reasoning': str(e)}

    async def _evaluate_coro(self, result_coro):
        """Helper to parse evaluation result"""
        result = await result_coro
        return self._parse_json(result.content)

    async def _summarize_topic(self, topic_name: str, articles: List[Dict], recent_context: str) -> str:
        """Generate HTML summary for a single topic"""
        articles_text = '\n\n'.join(
            f"SOURCE: {a['source']}\nURL: {a['url']}\nTITLE: {a['title']}\nCONTENT: {a['content'][:800]}"
            for a in articles[:self.max_articles]
        )

        result = await self.topic_chain.invoke({
            'topic_name': topic_name,
            'recent_context': recent_context or 'None',
            'articles': articles_text,
            'voice_instructions': VOICE_INSTRUCTIONS
        })
        return result.content

    def _parse_json(self, content: str) -> dict:
        """Parse JSON from LLM response"""
        content = content.strip()
        if content.startswith('```'):
            content = content.split('```')[1]
            if content.startswith('json'):
                content = content[4:]
        return json.loads(content.strip())
