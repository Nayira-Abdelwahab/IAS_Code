from langgraph.checkpoint.memory import InMemorySaver

# Store conversations for all sessions
memory = InMemorySaver()

# Default thread ID for tests and non-UI usage
DEFAULT_THREAD_ID = "smart-study-assistant-default"