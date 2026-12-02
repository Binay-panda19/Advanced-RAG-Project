
# ============================================================
# Configure Logfire before importing application modules
# ============================================================

import logfire
import logging
from app.analytics import record_cache_analytics, get_cache_records

logging.basicConfig(level=logging.WARNING)

logging.getLogger("nemoguardrails").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpx2").setLevel(logging.WARNING)
logging.getLogger("numexpr").setLevel(logging.WARNING)

import os
import traceback

from dotenv import load_dotenv

load_dotenv()
logfire.configure(token=os.getenv("LOGFIRE_TOKEN"))

from fastapi import FastAPI, Response
from pydantic import BaseModel
from typing import Optional

from app.agents.graph import rag_agent
from app.guardrails.rails import initialize_rails, guard


# Initialize FastAPI
app = FastAPI(title="Enterprise Agentic RAG API")


@app.on_event("startup")
def startup_event():
    initialize_rails()


class QueryRequest(BaseModel):
    q: str
    thread_id: Optional[str] = "default_user"


@app.get("/")
def home():
    return {"message": "Enterprise LangGraph RAG API is live."}


@app.get("/graph")
def get_graph_image():
    """
    Returns the Mermaid image of the agent's workflow.
    """
    try:
        png_bytes = rag_agent.get_graph().draw_mermaid_png()
        return Response(content=png_bytes, media_type="image/png")
    except Exception as e:
        return {"error": f"Could not generate graph image: {e}"}


@app.post("/query")
def query(request: QueryRequest):
    """
    Executes the LangGraph RAG flow and returns
    individual planner and responder cache information.
    """

    q = request.q
    thread_id = request.thread_id

    initial_state = {
        "messages": [{"role": "user", "content": q}],
        "current_query": q,
        "documents": [],
        "plan": ["Start"],
        "status": "Initializing Graph...",

        # Cache monitoring defaults
        "planner_cache_status": "UNKNOWN",
        "planner_cache_key": None,
        "responder_cache_status": "UNKNOWN",
        "responder_cache_key": None,
    }

    config = {"configurable": {"thread_id": thread_id}}

    try:
        # Gate 1: NeMo Guardrails
        guard_result = guard(q)

        if guard_result is None:
            raise ValueError("guard() returned None instead of a tuple")

        rail_fired, rail_response = guard_result

        if rail_fired:
            logfire.info(
                f"Request blocked by guardrails | thread={thread_id}"
            )

            return {
                "question": q,
                "answer": rail_response,
                "thought_process": [
                    "Intent: Guardrails Fired",
                    "Retrieval: Skipped"
                ],
                "status": "Blocked by guardrails.",
                "sources": [],

                "cache": {
                    "planner": {
                        "status": "NOT_RUN",
                        "cache_key": None
                    },
                    "responder": {
                        "status": "NOT_RUN",
                        "cache_key": None
                    }
                }
            }

        # Gate 2: LangGraph RAG pipeline
        final_output = rag_agent.invoke(
            initial_state,
            config=config
        )

        cache_info = {
            "planner": {
                "status": final_output.get("planner_cache_status", "UNKNOWN"),
                "cache_key": final_output.get("planner_cache_key")
            },
            "responder": {
                "status": final_output.get("responder_cache_status", "UNKNOWN"),
                "cache_key": final_output.get("responder_cache_key")
            }
        }

        record_cache_analytics(
            cache_info["planner"]["status"],
            cache_info["responder"]["status"]
        )

        return {
            "question": q,
            "answer": final_output.get("final_answer"),
            "thought_process": final_output.get("plan"),
            "status": final_output.get("status"),
            "sources": final_output.get("documents", []),
            "cache": cache_info
        }
    
    except Exception as e:
        traceback.print_exc()
        logfire.exception("Backend execution failed")

        return {
            "question": q,
            "answer": "Internal server error.",
            "thought_process": ["Error encountered during execution."],
            "status": "error",
            "sources": [],

            "cache": {
                "planner": {
                    "status": "UNKNOWN",
                    "cache_key": None
                },
                "responder": {
                    "status": "UNKNOWN",
                    "cache_key": None
                }
            }
        }

@app.get("/analyze")
def analyze_cache():
    """
    Returns historical Redis cache analytics.
    """

    records = get_cache_records()

    planner_hits = sum(
        1 for r in records if r["planner_status"] == "HIT"
    )
    planner_misses = sum(
        1 for r in records if r["planner_status"] == "MISS"
    )

    responder_hits = sum(
        1 for r in records if r["responder_status"] == "HIT"
    )
    responder_misses = sum(
        1 for r in records if r["responder_status"] == "MISS"
    )

    total_hits = planner_hits + responder_hits
    total_misses = planner_misses + responder_misses
    total_calls = total_hits + total_misses

    hit_rate = (
        (total_hits / total_calls) * 100
        if total_calls else 0
    )

    return {
        "summary": {
            "total_requests": len(records),
            "total_cacheable_calls": total_calls,
            "total_hits": total_hits,
            "total_misses": total_misses,
            "hit_rate": round(hit_rate, 2),
            "estimated_llm_calls_avoided": total_hits
        },
        "planner": {
            "hits": planner_hits,
            "misses": planner_misses
        },
        "responder": {
            "hits": responder_hits,
            "misses": responder_misses
        },
        "history": records
    }