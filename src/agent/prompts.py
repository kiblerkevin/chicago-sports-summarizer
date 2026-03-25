import yaml
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Output schemas for structured parsing
# ---------------------------------------------------------------------------

class CategorizationResult(BaseModel):
    """Schema for article categorization output"""
    topics: list[str] = Field(description="List of topic names assigned to the article")
    confidence: float = Field(description="Confidence score from 0 to 1")
    reasoning: str = Field(description="Brief explanation of categorization")


class EvaluationResult(BaseModel):
    """Schema for summary evaluation output"""
    accuracy: float = Field(description="Accuracy score from 1.0 to 5.0")
    completeness: float = Field(description="Completeness score from 1.0 to 5.0")
    readability: float = Field(description="Readability score from 1.0 to 5.0")
    source_diversity: float = Field(description="Source diversity score from 1.0 to 5.0")
    overall: float = Field(description="Overall score from 1.0 to 5.0")
    reasoning: str = Field(description="Brief explanation of scores")


# ---------------------------------------------------------------------------
# Voice loader
# ---------------------------------------------------------------------------

def _load_voice(config_path='config/voice.yaml') -> str:
    """Build a voice instruction block from voice.yaml to inject into prompts"""
    with open(config_path, 'r') as f:
        voice = yaml.safe_load(f)

    lines = ['VOICE & STYLE GUIDE:', f"  Tone: {voice.get('tone', '')}",
             f"  Perspective: {voice.get('perspective', '')}"]

    rules = voice.get('style_rules', [])
    if rules:
        lines.append('  Style rules:')
        lines.extend(f"    - {r}" for r in rules)

    avoid = voice.get('avoid', [])
    if avoid:
        lines.append('  Avoid:')
        lines.extend(f"    - {a}" for a in avoid)

    examples = voice.get('few_shot_examples', [])
    if examples:
        lines.append('\nEXAMPLE WRITING SAMPLES (match this voice exactly):')
        for ex in examples:
            lines.append(f"  [{ex.get('topic', 'Example')}]")
            lines.append(f"  {ex.get('text', '').strip()}")

    return '\n'.join(lines)


VOICE_INSTRUCTIONS = _load_voice()

# ---------------------------------------------------------------------------
# Categorization
# ---------------------------------------------------------------------------

CATEGORIZE_PROMPT = ChatPromptTemplate.from_template("""
You are a Chicago sports news editor. Categorize the following article into one or more of the topics below.

TOPICS:
{topics}

ARTICLE TITLE: {title}
ARTICLE CONTENT: {content}

Return a JSON object with this exact structure:
{{
  "topics": ["Topic Name 1", "Topic Name 2"],
  "confidence": 0.95,
  "reasoning": "Brief explanation"
}}

Rules:
- Only use topic names from the list above
- Assign multiple topics if the article genuinely covers more than one
- confidence is a float between 0 and 1
- If the article is not relevant to Chicago sports, return {{"topics": [], "confidence": 0, "reasoning": "Not relevant"}}
""")

# Create a parser to enforce structured output
categorize_parser = JsonOutputParser(pydantic_object=CategorizationResult)
CATEGORIZE_CHAIN = CATEGORIZE_PROMPT | categorize_parser

# ---------------------------------------------------------------------------
# Summarization
# ---------------------------------------------------------------------------

SUMMARIZE_TOPIC_PROMPT = ChatPromptTemplate.from_template("""
You are writing a section of a daily Chicago sports blog post.

{voice_instructions}

Write a summary for the topic "{topic_name}" based on the articles below.

GUIDELINES:
- Synthesize across articles — do not summarize each article individually
- Highlight the most important facts, quotes, and implications
- Cite sources inline using the format: <a href="URL">Source Name</a>
- Keep the summary between 150-300 words
- Do not repeat information already covered in recent summaries (listed below)

RECENT COVERAGE TO AVOID REPEATING:
{recent_context}

ARTICLES:
{articles}

Return only the HTML content for this topic section, starting with a <p> tag. Do not include headings.
""")

SUMMARIZE_FULL_PROMPT = ChatPromptTemplate.from_template("""
You are assembling a daily Chicago sports blog post.

{voice_instructions}

DATE: {date}
TOPIC SUMMARIES:
{topic_summaries}

Return a complete HTML document body (no <html> or <head> tags) with:
- An <h1> title for the post that reflects your voice
- A brief intro paragraph in your voice
- Each topic as an <h2> section with its summary
- A closing paragraph in your voice

Use clean, semantic HTML. Do not include inline styles.
""")

# ---------------------------------------------------------------------------
# LLM-as-Judge Evaluation
# ---------------------------------------------------------------------------

EVALUATE_PROMPT = ChatPromptTemplate.from_template("""
You are evaluating the quality of a Chicago sports news summary.

SUMMARY:
{summary}

SOURCE ARTICLES USED:
{articles}

Score the summary on each dimension from 1.0 to 5.0:
- accuracy: Are facts correct and properly attributed to sources?
- completeness: Are all major stories from the source articles covered?
- readability: Is it engaging, well-structured, and appropriate for a sports blog?
- source_diversity: Does it draw from multiple sources rather than just one?

Return a JSON object with this exact structure:
{{
  "accuracy": 4.5,
  "completeness": 4.0,
  "readability": 4.5,
  "source_diversity": 3.5,
  "overall": 4.1,
  "reasoning": "Brief explanation of scores"
}}
""")

# Create a parser to enforce structured evaluation output
evaluate_parser = JsonOutputParser(pydantic_object=EvaluationResult)
EVALUATE_CHAIN = EVALUATE_PROMPT | evaluate_parser
