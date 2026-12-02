from langchain_openai import ChatOpenAI
from app.config import settings


def get_langchain_llm(feature: str = "rag") -> ChatOpenAI:
    """
    Returns a LangChain ChatOpenAI instance connected to LiteLLM.

    Architecture:
        LangChain -> LiteLLM Gateway -> Groq
    """

    return ChatOpenAI(
        model=settings.LITELLM_MODEL,
        api_key=settings.LITELLM_API_KEY,
        base_url=settings.LITELLM_BASE_URL,
        temperature=0,
    )
