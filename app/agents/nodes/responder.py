
import logfire

from app.agents.state import AgentState
from app.gateway.client import get_langchain_llm, get_cache_info


# LiteLLM-backed LLM for response generation
llm = get_langchain_llm(feature="responder")


def generate_node(state: AgentState):
    """
    Synthesizes a response using documentation context
    and conversation history, while tracking cache status.
    """

    query = state["current_query"]

    history_str = ""

    for msg in state["messages"][:-1]:
        role = "User" if msg["role"] == "user" else "Assistant"
        history_str += f"{role}: {msg['content']}\n"

    user_msg = (
        state["messages"][-1]["content"]
        if state["messages"]
        else ""
    )

    if query == "CONVERSATIONAL":

        logfire.info(
            "Generating conversational response using memory."
        )

        prompt = f"""
        You are a friendly and helpful Enterprise AI Assistant.

        Answer the user's latest message using the
        CONVERSATION HISTORY below.

        CONVERSATION HISTORY:
        {history_str}

        LATEST MESSAGE:
        "{user_msg}"
        """

    else:

        logfire.info(
            "Generating technical RAG response."
        )

        max_context_chars = 25000
        full_context = ""

        for doc in state["documents"]:
            if len(full_context) + len(doc) < max_context_chars:
                full_context += doc + "\n\n"
            else:
                logfire.warning(
                    "Context truncated to fit model limits."
                )
                break

        prompt = f"""
        You are a Senior Technical Architect.

        Answer the question using the TECHNICAL CONTEXT provided.

        TECHNICAL CONTEXT:
        {full_context}

        CONVERSATION HISTORY:
        {history_str}

        USER QUESTION:
        "{user_msg}"
        """

    with logfire.span("LLM Synthesis"):

        try:

            response = llm.invoke(prompt)

            logfire.info(
                "LLM RESPONSE METADATA",
                metadata=response.response_metadata
            )

            content = response.content
            cache_info = get_cache_info(response)

            logfire.info(
                "Responder cache status",
                cache_status=cache_info["status"],
                cache_key=cache_info["cache_key"]
            )

            return {
                "final_answer": content,
                "status": "Response generated.",

                "plan": state["plan"],

                "messages": [
                    {
                        "role": "assistant",
                        "content": content
                    }
                ],

                "responder_cache_status": cache_info["status"],
                "responder_cache_key": cache_info["cache_key"]
            }

        except Exception as e:

            logfire.error(
                f"LLM Generation failed: {e}"
            )

            raise
