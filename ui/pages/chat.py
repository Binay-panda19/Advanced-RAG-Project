import os
import time
import streamlit as st
import requests
import logfire


# ============================================================
# PAGE CONTENT
# ============================================================

AI_AVATAR = "🤖"
USER_AVATAR = "👤"

st.title("🤖 Enterprise Agentic Assistant")

st.caption(
    "Ask questions about your enterprise documentation."
)


# ============================================================
# DISPLAY CONVERSATION HISTORY
# ============================================================

for message in st.session_state.messages:

    avatar = (
        AI_AVATAR
        if message["role"] == "assistant"
        else USER_AVATAR
    )

    with st.chat_message(
        message["role"],
        avatar=avatar
    ):
        st.markdown(message["content"])


# ============================================================
# CHAT INPUT
# ============================================================

if prompt := st.chat_input(
    "Ask about your documentation..."
):

    with logfire.span(
        "User Chat Interaction",
        user_query=prompt,
        session_id=st.session_state.session_id
    ):

        # Store user message
        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })

        with st.chat_message(
            "user",
            avatar=USER_AVATAR
        ):
            st.markdown(prompt)


        # ====================================================
        # ASSISTANT RESPONSE
        # ====================================================

        with st.chat_message(
            "assistant",
            avatar=AI_AVATAR
        ):

            with st.status(
                "🔍 Agent is thinking...",
                expanded=True
            ) as status:

                try:

                    # ----------------------------------------
                    # CALL FASTAPI BACKEND
                    # ----------------------------------------

                    with logfire.span("Calling RAG Backend"):

                        base_url = os.getenv(
                            "BACKEND_URL",
                            "http://localhost:8000"
                        )

                        url = f"{base_url}/query"

                        payload = {
                            "q": prompt,
                            "thread_id": st.session_state.session_id
                        }

                        response = requests.post(
                            url,
                            json=payload,
                            timeout=60
                        )

                        response.raise_for_status()

                        data = response.json()


                    # ----------------------------------------
                    # AGENT REASONING STEPS
                    # ----------------------------------------

                    steps = data.get("thought_process", [])

                    for step in steps:
                        st.write(f"⚙️ {step}")


                    # ----------------------------------------
                    # RETRIEVED SOURCES
                    # ----------------------------------------

                    sources = data.get("sources", [])

                    if sources:

                        with st.expander(
                            "📄 View Retrieved Context (Sources)"
                        ):

                            for i, source in enumerate(sources):

                                preview = (
                                    source[:100]
                                    .replace("\n", " ")
                                    + "..."
                                )

                                with st.expander(
                                    f"Chunk {i + 1}: {preview}"
                                ):
                                    st.info(source)


                    status.update(
                        label="✅ Answer Synthesized",
                        state="complete",
                        expanded=False
                    )


                except Exception as e:

                    logfire.error(
                        f"UI-Backend Connection Failed: {e}"
                    )

                    status.update(
                        label="❌ Request Failed",
                        state="error"
                    )

                    st.error(f"Could not process your request: {e}")

                    st.stop()


            # =================================================
            # STREAM FINAL ANSWER
            # =================================================

            answer_placeholder = st.empty()

            full_answer = data.get(
                "answer",
                "No response received."
            )

            curr_text = ""

            for char in full_answer:

                curr_text += char

                answer_placeholder.markdown(
                    curr_text + "▌"
                )

                time.sleep(0.005)

            answer_placeholder.markdown(full_answer)


            # =================================================
            # REDIS CACHE MONITOR
            # =================================================

            cache_info = data.get("cache", {})

            planner_info = cache_info.get("planner", {})
            responder_info = cache_info.get("responder", {})


            def display_cache_status(label, info):

                cache_status = (
                    info.get("status", "UNKNOWN") or "UNKNOWN"
                ).upper()

                if cache_status == "HIT":

                    st.success(
                        f"🟢 {label}: REDIS CACHE HIT"
                    )

                elif cache_status == "MISS":

                    st.warning(
                        f"🟡 {label}: CACHE MISS → LLM CALLED"
                    )

                elif cache_status == "NOT_RUN":

                    st.info(
                        f"⚪ {label}: NOT EXECUTED"
                    )

                else:

                    st.info(
                        f"🔵 {label}: STATUS UNKNOWN"
                    )


            with st.expander(
                "⚡ LLM & Redis Cache Monitor",
                expanded=True
            ):

                col1, col2 = st.columns(2)

                with col1:
                    display_cache_status(
                        "PLANNER",
                        planner_info
                    )

                with col2:
                    display_cache_status(
                        "RESPONDER",
                        responder_info
                    )


                with st.expander("View Cache Keys"):

                    st.write("Planner Cache Key")

                    st.code(
                        planner_info.get("cache_key")
                        or "Not available",
                        language="text"
                    )

                    st.write("Responder Cache Key")

                    st.code(
                        responder_info.get("cache_key")
                        or "Not available",
                        language="text"
                    )


            # =================================================
            # SAVE ASSISTANT MESSAGE
            # =================================================

            st.session_state.messages.append({
                "role": "assistant",
                "content": full_answer
            })
