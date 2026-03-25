import asyncio
from langchain.agents import create_agent
from langchain_core.prompts import ChatPromptTemplate
from utils.logger import setup_logger
from config.observability_config import config

logger = setup_logger(__name__)

AGENT_SYSTEM_PROMPT = """You are an AI agent that produces a daily Chicago sports news summary for a blog.

Execute the following steps in order using the available tools:
1. fetch_news - Collect and deduplicate articles from all sources
2. categorize_articles - Assign topics to each article
3. generate_summary - Generate the HTML blog post
4. evaluate_summary - Score the summary quality

Complete all four steps every run. If a step returns an error, log it and continue to the next step."""


class AgentOrchestrator:
    def __init__(self, llm, tools):
        """Initialize agent with tools and LLM.
        
        Args:
            llm: LangChain ChatModel instance
            tools: List of Tool objects (from make_tools)
        """
        self.llm = llm
        self.tools = tools
        # Create agent using the new create_agent API
        # This returns a CompiledStateGraph that can be invoked
        self.agent = create_agent(
            model=llm,
            tools=tools,
            system_prompt=AGENT_SYSTEM_PROMPT
        )

    async def run(self, metadata: dict = None) -> str:
        """Execute the full summarization pipeline asynchronously.
        
        Args:
            metadata: Optional metadata to include in trace (article count, etc.)
        """
        logger.info("Starting agent execution")
        try:
            # invoke is sync, but we wrap it to allow awaiting
            # Note: LangChain agents created with create_agent() automatically
            # trace to LangSmith if LANGSMITH_API_KEY is set
            result = await asyncio.to_thread(
                self.agent.invoke,
                {'input': 'Run the daily Chicago sports summary pipeline.'}
            )
            output = result.get('output', '')
            logger.info("Agent execution complete")
            return output
        except Exception as e:
            logger.error(f"Agent execution failed: {e}", exc_info=True)
            raise
