
import os
import uuid
import streamlit as st
import logfire
from dotenv import load_dotenv


# ============================================================
# ENVIRONMENT CONFIGURATION
# ============================================================

env_path = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", ".env")
)

load_dotenv(dotenv_path=env_path)


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Enterprise Agentic RAG",
    page_icon="🤖",
    layout="wide"
)


# ============================================================
# LOGFIRE INITIALIZATION
# ============================================================

try:
    token = os.getenv("LOGFIRE_TOKEN")

    if not token:
        raise ValueError("LOGFIRE_TOKEN is missing.")

    logfire.configure(token=token)

    LOGFIRE_STATUS = "Connected & Tracing"

except Exception as e:
    print(f"Logfire Init Error: {e}")
    LOGFIRE_STATUS = f"Standby (Error: {e})"


# ============================================================
# SESSION MANAGEMENT
# ============================================================

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

    logfire.info(
        f"New User Session Created: {st.session_state.session_id}"
    )

if "messages" not in st.session_state:
    st.session_state.messages = []


# ============================================================
# PAGE NAVIGATION
# ============================================================

chat_page = st.Page(
    "pages/chat.py",
    title="RAG Chat",
    icon="💬",
    default=True
)

analytics_page = st.Page(
    "pages/analytics.py",
    title="Cache Analytics",
    icon="📊"
)

evals_page = st.Page(
    "pages/evals.py",
    title="Eval Suite",
    icon="🧪"
)

pg = st.navigation(
    [
        chat_page,
        analytics_page,
        evals_page
    ],
    position="sidebar"
)


# ============================================================
# AGENT OS SIDEBAR
# ============================================================

with st.sidebar:

    st.title("🧠 Agent OS")

    st.success(f"Logfire: {LOGFIRE_STATUS}")

    st.info(
        f"Memory ID: {st.session_state.session_id[:8]}"
    )

    st.divider()

    if st.button(
        "🗑️ Clear History & Memory",
        width="stretch",
        type="primary"
    ):

        logfire.warn(
            f"Memory Wipe Triggered: {st.session_state.session_id}"
        )

        st.session_state.messages = []
        st.session_state.session_id = str(uuid.uuid4())

        logfire.info(
            f"New Session Created: {st.session_state.session_id}"
        )

        st.rerun()


# ============================================================
# RUN SELECTED PAGE
# ============================================================

pg.run()
