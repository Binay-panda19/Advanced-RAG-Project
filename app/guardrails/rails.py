import logfire
from langchain_openai import ChatOpenAI
from nemoguardrails import RailsConfig, LLMRails

from app.config import settings
from app.guardrails.colang_rules import COLANG_CONTENT, YAML_CONTENT, RAIL_INDICATORS


_rails: LLMRails | None = None



def initialize_rails() -> None:
    """
    Build the NeMo LLMRails singleton at app startup.
    Uses LiteLLM Gateway for guardrail intent classification.
    """

    global _rails

    guard_llm = ChatOpenAI(
        api_key=settings.LITELLM_API_KEY,
        model=settings.LITELLM_MODEL2,
        base_url=settings.LITELLM_BASE_URL,
        temperature=0
    )

    config = RailsConfig.from_content(
        colang_content=COLANG_CONTENT,
        yaml_content=YAML_CONTENT
    )

    _rails = LLMRails(config, llm=guard_llm)

    logfire.info(
        "NeMo Guardrails initialized through LiteLLM Gateway."
    )
 




def guard(message: str) -> tuple[bool, str | None]:

    # Fail closed: never allow RAG to run without the safety layer.
    if _rails is None:
        logfire.error("Guardrails not initialized. Blocking request.")
        return True, "The safety layer is unavailable. Please try again later."

    with logfire.span("Guardrails Check"):

        result = _rails.generate(
            messages=[{"role": "user", "content": message}]
        )

        # Extract the assistant response safely.
        if isinstance(result, dict):
            content = result.get("content", "")

        elif hasattr(result, "response"):
            response = result.response

            if isinstance(response, list) and response:
                content = response[0].get("content", "")
            elif isinstance(response, str):
                content = response
            else:
                content = ""

        elif hasattr(result, "content"):
            content = result.content

        else:
            content = str(result)

        content = str(content).strip()

        # Case-insensitive matching against known rail responses.
        normalized_content = content.casefold()

        fired = any(
            indicator.casefold() in normalized_content
            for indicator in RAIL_INDICATORS
        )

        if fired:
            logfire.warning(
                f"Guardrails fired | query='{message[:80]}'"
            )
            return True, content

        logfire.info("Guardrails passed.")

        return False, None
