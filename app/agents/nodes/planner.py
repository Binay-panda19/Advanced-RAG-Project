import hashlib
from app.agents.state import AgentState
from app.gateway.client import get_langchain_llm, get_cache_info
import logfire

# LiteLLM-backed LLM for planning
llm = get_langchain_llm(feature="planner")


def planner_node(state: AgentState):
    """
    Determine whether retrieval is needed based on conversation history.
    """

    history = ""

    for msg in state["messages"][:-1]:
        role = "User" if msg["role"] == "user" else "Assistant"
        history += f"{role}: {msg['content']}\n"

    user_message = (
        state["messages"][-1]["content"]
        if state["messages"]
        else ""
    )

    prompt = f"""
    You are an intelligent assistant planner.

    Analyze the conversation and classify the latest user message.

    CONVERSATION HISTORY:
    {history}

    LATEST USER MESSAGE:
    {user_message}

    Instructions:
    1. If the latest message is a greeting or can be answered using
       only the conversation history, output exactly:
       CONVERSATIONAL

    2. If the latest message requires technical research or external
       knowledge, output a short, clear search query.

    Rules:
    - Return plain text only.
    - Do not use Markdown.
    - Do not use quotation marks.
    - Do not explain your decision.
    - Never return an empty response.
    """

    with logfire.span("🧠 Planner Decision"):
        prompt_hash = hashlib.sha256(
            prompt.encode("utf-8")
        ).hexdigest()

        logfire.info(
            "PLANNER PROMPT FINGERPRINT",
            prompt_hash=prompt_hash,
            prompt_length=len(prompt)
        )

        response = llm.invoke(prompt)

        decision = response.content.strip()
        cache_info = get_cache_info(response)

        logfire.info(
            "Planner cache status",
            cache_status=cache_info["status"]
        )

        logfire.info(f"Intent identified: {decision}")

    if decision == "CONVERSATIONAL":
        return {
            "current_query": "CONVERSATIONAL",
            "status": "Handling conversationally (using memory)...",
            "plan": [
                "Intent: Conversational/Memory",
                "Retrieval: Skipped"
            ],
            "planner_cache_status": cache_info["status"],
            "planner_cache_key": cache_info["cache_key"]
        }

    return {
        "current_query": decision,
        "status": f"Technical research needed. Searching for: {decision}",
        "plan": [
            "Intent: Technical",
            f"Search Term: {decision}"
        ],
        "planner_cache_status": cache_info["status"],
        "planner_cache_key": cache_info["cache_key"]
    }
