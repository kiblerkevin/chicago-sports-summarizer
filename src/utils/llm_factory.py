import os
import yaml
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

def get_llm(config_path='config/llm_config.yaml'):
    """Return configured LLM instance, falling back to secondary provider on failure"""
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    primary = config['primary_provider']
    fallback = config['fallback_provider']

    try:
        llm = _build_llm(primary, config)
        logger.info(f"Using LLM provider: {primary}")
        return llm
    except Exception as e:
        logger.warning(f"Primary provider '{primary}' failed: {e}. Trying fallback '{fallback}'")
        llm = _build_llm(fallback, config)
        logger.info(f"Using fallback LLM provider: {fallback}")
        return llm

def _build_llm(provider: str, config: dict):
    """Instantiate LLM for the given provider"""
    if provider == 'claude':
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY not set")
        cfg = config['claude']
        return ChatAnthropic(
            model=cfg['model'],
            temperature=cfg['temperature'],
            max_tokens=cfg['max_tokens'],
            anthropic_api_key=api_key
        )
    elif provider == 'gemini':
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not set")
        cfg = config['gemini']
        return ChatGoogleGenerativeAI(
            model=cfg['model'],
            temperature=cfg['temperature'],
            max_output_tokens=cfg['max_output_tokens'],
            google_api_key=api_key
        )
    else:
        raise ValueError(f"Unknown LLM provider: {provider}")
