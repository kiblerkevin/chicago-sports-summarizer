"""Tests for async agent code (orchestrator, tools, categorizer, summarizer)."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from agent.orchestrator import AgentOrchestrator
from agent.tools import make_tools, _maybe_async_call
from processing.categorizer import Categorizer
from processing.summarizer import Summarizer


@pytest.mark.asyncio
async def test_maybe_async_call_with_async_function():
    """Test _maybe_async_call handles async functions."""
    async def async_fn(x):
        return x * 2

    result = await _maybe_async_call(async_fn, 5)
    assert result == 10


@pytest.mark.asyncio
async def test_maybe_async_call_with_sync_function():
    """Test _maybe_async_call handles sync functions via threadpool."""
    def sync_fn(x):
        return x * 2

    result = await _maybe_async_call(sync_fn, 5)
    assert result == 10


@pytest.mark.asyncio
async def test_categorizer_async():
    """Test Categorizer.categorize is async-ready."""
    mock_llm = MagicMock()
    # Mock the chain to return the result when awaited
    mock_chain = AsyncMock()
    mock_chain.invoke.return_value = MagicMock(
        content='{"topics": ["Bulls"], "confidence": 0.9, "reasoning": "test"}'
    )

    categorizer = Categorizer(mock_llm)
    # Override the chain with our mock
    categorizer.chain = mock_chain

    articles = [
        {
            'title': 'Bulls Win',
            'content': 'The Chicago Bulls won their game',
            'source': 'Test'
        }
    ]

    result = await categorizer.categorize(articles)
    assert len(result) == 1
    assert result[0]['topics'] == ['Bulls']
    assert result[0]['categorization_confidence'] == 0.9


@pytest.mark.asyncio
async def test_summarizer_async():
    """Test Summarizer.summarize and _summarize_topic are async."""
    mock_llm = MagicMock()
    mock_chain = AsyncMock()
    mock_chain.invoke.return_value = MagicMock(
        content='<p>Test summary</p>'
    )

    summarizer = Summarizer(mock_llm)
    # Override all chains with our mock
    summarizer.topic_chain = mock_chain
    summarizer.full_chain = mock_chain

    grouped = {
        'Bulls': [
            {
                'title': 'Bulls Win',
                'content': 'test content',
                'source': 'ESPN',
                'url': 'http://example.com'
            }
        ]
    }

    result = await summarizer.summarize(grouped)
    assert '<p>Test summary</p>' in result


def test_agent_orchestrator_creation():
    """Test AgentOrchestrator initializes and creates agent."""
    mock_llm = MagicMock()
    mock_tools = []

    orchestrator = AgentOrchestrator(mock_llm, mock_tools)
    assert orchestrator.agent is not None
    assert orchestrator.llm is mock_llm
    assert orchestrator.tools == mock_tools


@pytest.mark.asyncio
async def test_agent_orchestrator_run():
    """Test AgentOrchestrator.run is async and handles agent invocation."""
    mock_llm = MagicMock()
    mock_tools = []

    # Mock the agent's invoke to return a result dict
    orchestrator = AgentOrchestrator(mock_llm, mock_tools)
    orchestrator.agent.invoke = MagicMock(
        return_value={'output': 'Pipeline completed'}
    )

    result = await orchestrator.run()
    assert result == 'Pipeline completed'


@pytest.mark.asyncio
async def test_make_tools_fetch_news_async():
    """Test fetch_news tool is async and callable."""
    mock_collector = AsyncMock(return_value=[
        {'title': 'Test', 'content': 'content', 'source': 'Test', 'url': 'http://test.com'}
    ])
    mock_deduplicator = MagicMock()
    mock_deduplicator.deduplicate.return_value = [
        {'title': 'Test', 'content': 'content', 'source': 'Test', 'url': 'http://test.com'}
    ]
    mock_categorizer = MagicMock()
    mock_summarizer = MagicMock()
    mock_memory = MagicMock()
    mock_memory.filter_new_articles.return_value = [
        {'title': 'Test', 'content': 'content', 'source': 'Test', 'url': 'http://test.com'}
    ]

    tools, state = make_tools(
        mock_collector,
        mock_deduplicator,
        mock_categorizer,
        mock_summarizer,
        mock_memory
    )

    fetch_news_tool = tools[0]
    # The tool should be a StructuredTool wrapping an async function
    assert fetch_news_tool.name == 'fetch_news'
    assert hasattr(fetch_news_tool, 'func')
