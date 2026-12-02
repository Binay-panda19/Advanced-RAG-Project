
from langchain_openai import ChatOpenAI
from app.config import settings


def get_langchain_llm(feature: str = "rag") -> ChatOpenAI:
    """
    Returns a LangChain ChatOpenAI instance connected to LiteLLM.
    Captures response headers to identify Redis cache hits.
    """

    return ChatOpenAI(
        model=settings.LITELLM_MODEL,
        api_key=settings.LITELLM_API_KEY,
        base_url=settings.LITELLM_BASE_URL,
        temperature=0,
        include_response_headers=True,
    )


def get_cache_info(response):
    headers = response.response_metadata.get("headers", {})

    headers = {
        key.lower(): value
        for key, value in headers.items()
    }

    cache_key = headers.get("x-litellm-cache-key")

    if cache_key:
        return {
            "status": "HIT",
            "cache_key": cache_key
        }

    if headers.get("x-litellm-version"):
        return {
            "status": "MISS",
            "cache_key": None
        }

    return {
        "status": "UNKNOWN",
        "cache_key": None
    }
    """
    Extract LiteLLM cache information from LangChain AIMessage.
    """
    metadata = response.response_metadata or {}
    headers = metadata.get("headers", {})

    # Convert headers to a normal dictionary
    headers = dict(headers) if headers else {}

    # Normalize header names
    headers = {
        str(key).lower(): value
        for key, value in headers.items()
    }

    cache_key = headers.get("x-litellm-cache-key")

    print("\n========== CACHE DEBUG ==========")
    print("Metadata keys:", list(metadata.keys()))
    print("Header keys:", list(headers.keys()))
    print("Cache key:", cache_key)
    print("=================================\n")

    if cache_key:
        return {"status": "HIT", "cache_key": cache_key}

    return {"status": "UNKNOWN", "cache_key": None}