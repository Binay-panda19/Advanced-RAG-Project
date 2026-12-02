
import streamlit as st
import requests
import pandas as pd

API_BASE_URL = "http://localhost:8000"

st.title("📊 Redis Cache Analytics")
st.caption(
    "Historical performance of your Enterprise Agentic RAG pipeline."
)

# Fetch analytics from FastAPI
try:
    response = requests.get(
        f"{API_BASE_URL}/analyze",
        timeout=10
    )
    response.raise_for_status()

    data = response.json()

    summary = data["summary"]
    planner = data["planner"]
    responder = data["responder"]
    history = data["history"]

    # Overall metrics
    st.subheader("Overall Performance")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Cacheable Calls",
        summary["total_cacheable_calls"]
    )
    col2.metric("Cache Hits", summary["total_hits"])
    col3.metric("Cache Misses", summary["total_misses"])
    col4.metric("Cache Hit Rate", f'{summary["hit_rate"]}%')

    st.info(
        f'⚡ Estimated LLM calls avoided: '
        f'{summary["estimated_llm_calls_avoided"]}'
    )

    st.divider()

    # Component-wise analytics
    st.subheader("Planner vs Responder")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### Planner")

        total = planner["hits"] + planner["misses"]
        rate = planner["hits"] / total * 100 if total else 0

        st.metric("Hit Rate", f"{rate:.2f}%")

        planner_chart = pd.DataFrame(
            {"Calls": [planner["hits"], planner["misses"]]},
            index=["HIT", "MISS"]
        )

        st.bar_chart(planner_chart)

    with col2:
        st.markdown("#### Responder")

        total = responder["hits"] + responder["misses"]
        rate = responder["hits"] / total * 100 if total else 0

        st.metric("Hit Rate", f"{rate:.2f}%")

        responder_chart = pd.DataFrame(
            {"Calls": [responder["hits"], responder["misses"]]},
            index=["HIT", "MISS"]
        )

        st.bar_chart(responder_chart)

    st.divider()

    # Historical activity
    st.subheader("Recent Cache Activity")

    if history:
        df = pd.DataFrame(history)
        df["timestamp"] = pd.to_datetime(df["timestamp"])

        st.dataframe(
            df.sort_values("timestamp", ascending=False),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No cache activity recorded yet.")

except requests.exceptions.RequestException as e:
    st.error(f"Could not connect to the RAG API: {e}")

except (KeyError, ValueError) as e:
    st.error(f"Unexpected analytics response: {e}")
