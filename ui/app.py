import sys
from pathlib import Path

# Make the project root importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import uuid
import streamlit as st

from agent.agent import run_agent_with_steps
from mcp_server.session import restart_session
from rag.loader import DOCUMENTS_PATH
from rag.retriever import add_lecture, get_available_lectures


# Page configuration
st.set_page_config(
    page_title="Smart Study Assistant",
    page_icon="📚",
    layout="centered"
)


# ==========================================
# HELPERS
# ==========================================

def render_details(details: dict):
    """Show retrieved sources and agent steps."""

    if not details:
        return

    sources = details.get("sources", [])
    steps = details.get("steps", [])
    tools_used = details.get("tools_used", [])
    stats = details.get("stats", {})

    # Retrieved sources
    if sources:
        names = []

        for source in sources:
            page = source.get("page_number")
            label = source["document_name"]

            if page is not None:
                label += f" (p. {page})"

            names.append(label)

        st.caption("📎 Retrieved from: " + " · ".join(names))

    # Agent lifecycle
    if steps:
        with st.expander("🔍 Agent steps"):

            if tools_used:
                st.caption(
                    "Tools used: " + ", ".join(f"`{t}`" for t in tools_used)
                )

            st.markdown("🎯 **Goal received**")

            number = 0

            for step in steps:
                kind = step.get("type")

                if kind == "thinking":
                    number += 1
                    st.markdown(
                        f"🧠 **Step {number} – Reasoning:** deciding the next action"
                    )

                elif kind == "tool_call":
                    st.markdown(f"🛠️ **Action:** `{step.get('tool')}`")
                    st.code(step.get("input", ""), language=None)

                elif kind == "observation":
                    st.markdown(f"👀 **Observation** from `{step.get('tool')}`")
                    st.code(step.get("output", ""), language=None)

                elif kind == "error":
                    st.error(step.get("text", "Unknown error"))

            st.markdown("**Finished** – request processing completed")

            if stats:
                st.caption(
                    f"Model calls: {stats.get('model_calls', 0)} · "
                    f"Tool calls: {stats.get('tool_calls', 0)} · "
                    f"Total time: {stats.get('total_time', 0)} s"
                )


# ==========================================
# SESSION STATE
# ==========================================

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:
    st.title("📚 Smart Study Assistant")

    st.write(
        "Your AI-powered study assistant "
        "using LangChain, MCP, and RAG."
    )

    st.divider()

    # Upload new lectures
    st.subheader("📤 Upload Lectures")

    uploaded_files = st.file_uploader(
        "Choose PDF or TXT files",
        type=["pdf", "txt"],
        accept_multiple_files=True
    )

    if st.button(
        "📥 Process Lectures",
        use_container_width=True,
        disabled=not uploaded_files
    ):

        DOCUMENTS_PATH.mkdir(parents=True, exist_ok=True)

        for uploaded_file in uploaded_files:

            # Keep only the file name
            file_name = Path(
                uploaded_file.name.replace("\\", "/")
            ).name

            file_path = DOCUMENTS_PATH / file_name

            # Do not overwrite existing files
            if file_path.exists():
                st.warning(f"{file_name} already exists. Skipped.")
                continue

            try:
                # Save the uploaded file
                with file_path.open("xb") as file:
                    file.write(uploaded_file.getvalue())

                # Process and store in ChromaDB
                with st.spinner(f"Processing {file_name}..."):
                    chunks_count = add_lecture(file_path)
                    restart_session()  # so the server sees the new lecture

                st.success(
                    f"{file_name} added successfully! "
                    f"Chunks: {chunks_count}"
                )

            except Exception as error:
                st.error(f"Could not add {file_name}: {error}")
                st.info(
                    "The file may have been saved. "
                    "Check it before retrying."
                )

    st.divider()

    # Available lectures
    st.subheader("📖 Available Lectures")

    try:
        lectures = get_available_lectures()

        if lectures:
            for lecture in lectures:
                st.write(f"📄 {lecture}")
        else:
            st.info("No lectures added yet.")

    except Exception as error:
        st.error(f"Could not load lectures: {error}")

    st.divider()

    st.subheader("Available Features")

    st.write("🔎 Search uploaded lectures")
    st.write("📖 List available lectures")
    st.write("🧮 Calculate study time")
    st.write("🗓️ Count days until the exam")
    st.write("📅 Create study plans")
    st.write("💬 Remember conversation context")

    st.divider()

    if st.button("➕ New Chat", use_container_width=True):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.messages = []

        st.rerun()


# ==========================================
# MAIN PAGE
# ==========================================

st.title("📚 Smart Study Assistant")

st.caption("Ask questions, search lectures, and organize your study time.")


# Welcome message
if not st.session_state.messages:
    st.info(
        "Hello! Upload your lectures from the sidebar, "
        "then ask questions about them."
    )


# Display conversation history
for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])

        if message["role"] == "assistant":
            render_details(message.get("details"))


# Chat input
user_input = st.chat_input(
    "Ask me anything about your studies..."
)


if user_input:

    # Save user message
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    with st.chat_message("user"):
        st.markdown(user_input)

    # Generate assistant response
    with st.chat_message("assistant"):

        with st.spinner("Thinking..."):

            result = run_agent_with_steps(
                user_input,
                thread_id=st.session_state.thread_id
            )

        response = result["response"]

        # Read sources and tools_used from structured output
        structured = result.get("structured", {})

        details = {
            "sources": structured.get("sources", []),
            "tools_used": structured.get("tools_used", []),
            "steps": result.get("steps", []),
            "stats": result.get("stats", {}),
        }

        st.markdown(response)
        render_details(details)

    # Save assistant response
    st.session_state.messages.append({
        "role": "assistant",
        "content": response,
        "details": details
    })