from langchain.agents import AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

AGENT_PROMPT = PromptTemplate.from_template("""
You are an AI agent that produces a daily Chicago sports news summary for a blog.

Execute the following steps in order using the available tools:
1. fetch_news - Collect and deduplicate articles from all sources
2. categorize_articles - Assign topics to each article
3. generate_summary - Generate the HTML blog post
4. evaluate_summary - Score the summary quality

Complete all four steps every run. If a step returns an error, log it and continue to the next step.

Available tools:
{tools}

Tool names: {tool_names}

Use this format:
Thought: what step to take next
Action: tool name
Action Input: (leave blank)
Observation: tool result
... (repeat for each step)
Thought: All steps complete
Final Answer: Summary of what was accomplished and the quality scores

{agent_scratchpad}
""")

class AgentOrchestrator:
    def __init__(self, llm, tools):
        agent = create_react_agent(llm, tools, AGENT_PROMPT)
        self.executor = AgentExecutor(
            agent=agent,
            tools=tools,
            verbose=True,
            max_iterations=10,
            handle_parsing_errors=True
        )

    def run(self) -> str:
        """Execute the full summarization pipeline"""
        logger.info("Starting agent execution")
        try:
            result = self.executor.invoke({'input': 'Run the daily Chicago sports summary pipeline.'})
            output = result.get('output', '')
            logger.info("Agent execution complete")
            return output
        except Exception as e:
            logger.error(f"Agent execution failed: {e}", exc_info=True)
            raise
