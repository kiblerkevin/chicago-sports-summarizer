import asyncio
from langchain.tools import tool
from typing import Any
from utils.logger import setup_logger

logger = setup_logger(__name__)


async def _maybe_async_call(fn, *args, **kwargs):
    """Helper to call `fn` whether it's sync or async."""
    if asyncio.iscoroutinefunction(fn):
        return await fn(*args, **kwargs)
    else:
        # Run blocking sync call in threadpool
        return await asyncio.to_thread(fn, *args, **kwargs)

def make_tools(collector_fn, deduplicator, categorizer, summarizer, memory):
    """
    Build LangChain tools bound to the provided pipeline components.
    Returns a list of tools for the ReAct agent.
    
    Note: Tool execution is automatically traced to LangSmith by the agent
    created via create_agent() if LANGSMITH_API_KEY is set.
    """

    @tool
    async def fetch_news(_: str = '') -> str:
        """Fetch and deduplicate Chicago sports news articles from all sources.
        Returns a summary of how many articles were collected per source."""
        articles = await _maybe_async_call(collector_fn)
        unique = deduplicator.deduplicate(articles)
        filtered = memory.filter_new_articles(unique)

        # Store on the shared state dict so downstream tools can access
        _state['articles'] = filtered

        source_counts = {}
        for a in filtered:
            source_counts[a['source']] = source_counts.get(a['source'], 0) + 1

        summary = f"Collected {len(filtered)} new articles after deduplication and memory filter.\n"
        summary += '\n'.join(f"  {src}: {cnt}" for src, cnt in source_counts.items())
        return summary

    @tool
    async def categorize_articles(_: str = '') -> str:
        """Categorize collected articles into topics. Must run fetch_news first."""
        articles = _state.get('articles', [])
        if not articles:
            return "No articles to categorize. Run fetch_news first."
        categorized = await categorizer.categorize(articles)
        grouped = categorizer.group_by_topic(categorized)
        _state['grouped'] = grouped
        _state['articles'] = categorized

        result = f"Categorized {len(categorized)} articles into {len(grouped)} topics:\n"
        result += '\n'.join(f"  {topic}: {len(arts)} articles" for topic, arts in grouped.items())
        return result

    @tool
    async def generate_summary(_: str = '') -> str:
        """Generate HTML summary from categorized articles. Must run categorize_articles first."""
        grouped = _state.get('grouped', {})
        if not grouped:
            return "No categorized articles found. Run categorize_articles first."
        recent_context = memory.get_recent_context() if hasattr(memory, 'get_recent_context') else ''
        html = await summarizer.summarize(grouped, recent_context)
        _state['html_summary'] = html

        return f"Summary generated successfully ({len(html)} characters of HTML)."

    @tool
    async def evaluate_summary(_: str = '') -> str:
        """Evaluate the quality of the generated summary using LLM-as-judge."""
        html = _state.get('html_summary', '')
        articles = _state.get('articles', [])
        if not html:
            return "No summary to evaluate. Run generate_summary first."

        scores = await _maybe_async_call(getattr(summarizer, 'evaluate'), html, articles)
        _state['quality_scores'] = scores

        return (
            f"Quality evaluation complete:\n"
            f"  Accuracy:         {scores.get('accuracy', 0):.1f}/5.0\n"
            f"  Completeness:     {scores.get('completeness', 0):.1f}/5.0\n"
            f"  Readability:      {scores.get('readability', 0):.1f}/5.0\n"
            f"  Source Diversity: {scores.get('source_diversity', 0):.1f}/5.0\n"
            f"  Overall:          {scores.get('overall', 0):.1f}/5.0\n"
            f"  Reasoning: {scores.get('reasoning', '')}"
        )

    # Shared mutable state across tool calls within one agent run
    _state: dict[str, Any] = {}

    tools = [fetch_news, categorize_articles, generate_summary, evaluate_summary]
    return tools, _state
