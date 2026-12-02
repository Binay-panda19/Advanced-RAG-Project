
from typing import TypedDict, List, Annotated
import operator


class AgentState(TypedDict):
    messages: Annotated[List[dict], operator.add]
    current_query: str
    documents: List[str]
    plan: List[str]
    status: str
    final_answer: str

    # LiteLLM Redis cache monitoring
    planner_cache_status: str
    planner_cache_key: str
    responder_cache_status: str
    responder_cache_key: str
