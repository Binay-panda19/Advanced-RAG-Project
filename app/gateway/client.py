
from langchain_openai import ChatOpenAI
from app.config import settings


def get_langchain_llm(feature: str = "rag") -> ChatOpenAI:
    """
    Returns a LangChain ChatOpenAI instance connected to LiteLLM.
    Selects the model group based on the requested feature.
    """

    if feature == "guardrails":
        model = settings.LITELLM_MODEL2
    else:
        model = settings.LITELLM_MODEL

    return ChatOpenAI(
        model=model,
        api_key=settings.LITELLM_API_KEY,
        base_url=settings.LITELLM_BASE_URL,
        temperature=0,
        include_response_headers=True,
    )


def get_cache_info(response):
    """Extract LiteLLM cache information from a LangChain AIMessage."""

    metadata = response.response_metadata or {}
    headers = metadata.get("headers", {})

    headers = {
        str(key).lower(): value
        for key, value in dict(headers).items()
    }

    cache_key = headers.get("x-litellm-cache-key")

    if cache_key:
        return {"status": "HIT", "cache_key": cache_key}

    if headers.get("x-litellm-version"):
        return {"status": "MISS", "cache_key": None}

    return {"status": "UNKNOWN", "cache_key": None}
