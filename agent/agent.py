import os
import asyncio
import time
import logging
import re
import traceback

from contextlib import AsyncExitStack

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.callbacks import BaseCallbackHandler

try:
    from langgraph.errors import GraphRecursionError
except ImportError:
    class GraphRecursionError(Exception):
        pass

from agent.prompts import SYSTEM_PROMPT
from agent.memory import memory, DEFAULT_THREAD_ID
from langchain_google_genai import ChatGoogleGenerativeAI
from mcp_server.client import get_mcp_tools
from schemas import AgentResponse, Source


# Load .env FIRST
load_dotenv()


logger = logging.getLogger("studymate.agent")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(message)s")


# ==========================================
# SETTINGS
# ==========================================

MAX_ITERATIONS = 30

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

MAX_STEP_TEXT = 500

SOURCE_PATTERN = re.compile(r"Source:\s*(.+?)\s*\nPage:\s*(\d+|unknown)")


def _short(value, limit=MAX_STEP_TEXT) -> str:
    text = getattr(value, "content", value)
    text = str(text)
    return text if len(text) <= limit else text[:limit] + "..."


# ==========================================
# LIFECYCLE / PERFORMANCE CALLBACK
# ==========================================

class PerformanceCallback(BaseCallbackHandler):
    def __init__(self):
        self.model_starts = {}
        self.tool_starts = {}
        self.model_times = []
        self.tool_times = []
        self.model_errors = 0
        self.tool_errors = 0
        self.steps = []
        self.sources = []
        self.tools_used = []

    def on_chat_model_start(self, serialized, messages, *, run_id, **kwargs):
        self.model_starts[str(run_id)] = time.perf_counter()
        self.steps.append({"type": "thinking", "text": "Model is reasoning..."})
        logger.info("GEMINI START")

    def on_chat_model_end(self, response, *, run_id, **kwargs):
        run_id = str(run_id)
        if run_id in self.model_starts:
            duration = time.perf_counter() - self.model_starts.pop(run_id)
            self.model_times.append(duration)
            logger.info(f"GEMINI END: {duration:.2f} seconds")

    def on_chat_model_error(self, error, *, run_id, **kwargs):
        run_id = str(run_id)
        if run_id in self.model_starts:
            duration = time.perf_counter() - self.model_starts.pop(run_id)
            self.model_times.append(duration)
            self.model_errors += 1
            self.steps.append({"type": "error", "text": f"Model error: {_short(error)}"})
            logger.info(f"GEMINI ERROR after {duration:.2f} seconds: {error}")

    def on_tool_start(self, serialized, input_str, *, run_id, inputs=None, **kwargs):
        tool_name = (serialized or {}).get("name", "Unknown tool")
        tool_input = inputs if inputs else input_str
        self.tool_starts[str(run_id)] = (time.perf_counter(), tool_name)
        self.steps.append({"type": "tool_call", "tool": tool_name, "input": _short(tool_input)})
        if tool_name not in self.tools_used:
            self.tools_used.append(tool_name)
        logger.info(f"TOOL START: {tool_name}")

    def on_tool_end(self, output, *, run_id, **kwargs):
        run_id = str(run_id)
        if run_id in self.tool_starts:
            start_time, tool_name = self.tool_starts.pop(run_id)
            duration = time.perf_counter() - start_time
            self.tool_times.append((tool_name, duration))
            self.steps.append({"type": "observation", "tool": tool_name, "output": _short(output)})
            self._collect_sources(tool_name, output)
            logger.info(f"TOOL END: {tool_name} - {duration:.2f} seconds")

    def on_tool_error(self, error, *, run_id, **kwargs):
        run_id = str(run_id)
        if run_id in self.tool_starts:
            start_time, tool_name = self.tool_starts.pop(run_id)
            duration = time.perf_counter() - start_time
            self.tool_times.append((tool_name, duration))
            self.tool_errors += 1
            self.steps.append({"type": "error", "tool": tool_name, "text": f"Tool error: {_short(error)}"})
            logger.info(f"TOOL ERROR: {tool_name} after {duration:.2f} seconds")

    def _collect_sources(self, tool_name, output):
        if "search_study_material" not in tool_name:
            return
        text = _extract_text(getattr(output, "content", output))
        for name, page in SOURCE_PATTERN.findall(text):
            item = {"document_name": name.strip(), "page_number": int(page) if page.isdigit() else None}
            if item not in self.sources:
                self.sources.append(item)

    def print_report(self):
        logger.info("\n========== DETAILED PERFORMANCE ==========")
        logger.info(f"Gemini calls: {len(self.model_times)}")
        logger.info(f"Total Gemini time: {sum(self.model_times):.2f} seconds")
        logger.info(f"Gemini errors: {self.model_errors}")
        logger.info(f"Tool calls: {len(self.tool_times)}")
        for tool_name, duration in self.tool_times:
            logger.info(f"  {tool_name}: {duration:.2f} seconds")
        logger.info(f"Total tool time: {sum(d for _, d in self.tool_times):.2f} seconds")
        logger.info(f"Tool errors: {self.tool_errors}")
        logger.info("===========================================\n")


# ==========================================
# LOAD ENVIRONMENT VARIABLES
# ==========================================

load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GOOGLE_API_KEY or GEMINI_API_KEY was not found in the .env file")


# ==========================================
# INITIALIZE GEMINI MODEL
# ==========================================

llm = ChatGoogleGenerativeAI(
    model=MODEL_NAME,
    google_api_key=api_key,
    temperature=0,
)


# ==========================================
# HELPERS
# ==========================================

def _extract_text(content) -> str:
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                text_part = block.get("text")
            else:
                text_part = getattr(block, "text", None)
            if text_part:
                parts.append(text_part)
        return "\n".join(parts)
    return str(content)


def _root_cause(error: BaseException) -> BaseException:
    while getattr(error, "exceptions", None):
        error = error.exceptions[0]
    return error


def _friendly_error(error: Exception) -> str:
    if isinstance(error, GraphRecursionError):
        return f"I could not finish this request within the allowed number of steps ({MAX_ITERATIONS}). Please try a simpler or more specific question."

    text = str(error).lower()

    if "quota" in text or "429" in text or "rate" in text:
        return "The AI service is busy right now (rate limit). Please try again in a moment."

    if "api key" in text or "permission" in text or "401" in text or "403" in text:
        return "There is a problem with the AI service credentials. Please check the API key."

    return f"Sorry, something went wrong while processing your request. Please try again. (Details: {type(error).__name__}: {str(error)[:200]})"


def _build_structured(response: str, performance) -> dict:
    try:
        return AgentResponse(
            answer=response,
            sources=[Source(**s) for s in performance.sources],
            tools_used=performance.tools_used,
        ).model_dump()
    except Exception:
        return {"answer": response, "sources": [], "tools_used": []}


# ==========================================
# RUN AGENT
# ==========================================

async def run_agent_with_steps_async(
    user_input: str,
    thread_id: str = DEFAULT_THREAD_ID
) -> dict:

    if not user_input or not user_input.strip():
        return {"response": "Please enter a message.", "steps": [], "stats": {}}

    start_time = time.perf_counter()
    performance = PerformanceCallback()

    try:
        async with AsyncExitStack() as stack:
            logger.info("\nConnecting to MCP...")
            mcp_start = time.perf_counter()
            tools = await get_mcp_tools(stack)
            mcp_time = time.perf_counter() - mcp_start
            logger.info(f"MCP connected in {mcp_time:.2f} seconds")

            agent_start = time.perf_counter()
            study_agent = create_agent(
                model=llm,
                tools=tools,
                system_prompt=SYSTEM_PROMPT,
                checkpointer=memory
            )
            agent_time = time.perf_counter() - agent_start

            request_start = time.perf_counter()
            result = await study_agent.ainvoke(
                {"messages": [{"role": "user", "content": user_input}]},
                config={
                    "configurable": {"thread_id": thread_id},
                    "recursion_limit": MAX_ITERATIONS,
                    "callbacks": [performance],
                }
            )
            request_time = time.perf_counter() - request_start

            response = _extract_text(result["messages"][-1].content)

            if not response.strip():
                response = "I could not generate an answer. Please rephrase your question."

            total_time = time.perf_counter() - start_time

            logger.info("\n========== PERFORMANCE REPORT ==========")
            logger.info(f"MCP connection: {mcp_time:.2f} seconds")
            logger.info(f"Agent creation: {agent_time:.2f} seconds")
            logger.info(f"Agent execution: {request_time:.2f} seconds")
            logger.info(f"Total time: {total_time:.2f} seconds")
            logger.info("========================================")
            performance.print_report()

            return {
                "response": response,
                "structured": _build_structured(response, performance),
                "steps": performance.steps,
                "stats": {
                    "mcp_time": round(mcp_time, 2),
                    "agent_time": round(request_time, 2),
                    "total_time": round(total_time, 2),
                    "model_calls": len(performance.model_times),
                    "tool_calls": len(performance.tool_times),
                    "model_errors": performance.model_errors,
                    "tool_errors": performance.tool_errors,
                },
            }

    except Exception as error:
        root = _root_cause(error)

        logger.info(f"\nAGENT ERROR: {error!r}")
        logger.info(f"ROOT CAUSE: {type(root).__name__}: {root}")
        logger.info(traceback.format_exc())

        performance.steps.append({"type": "error", "text": _short(f"{type(root).__name__}: {root}")})
        performance.print_report()

        friendly = _friendly_error(root)

        return {
            "response": friendly,
            "structured": _build_structured(friendly, performance),
            "steps": performance.steps,
            "stats": {
                "total_time": round(time.perf_counter() - start_time, 2),
                "model_errors": performance.model_errors,
                "tool_errors": performance.tool_errors,
            },
        }


async def run_agent_async(user_input: str, thread_id: str = DEFAULT_THREAD_ID) -> str:
    result = await run_agent_with_steps_async(user_input, thread_id)
    return result["response"]


def run_agent_with_steps(user_input: str, thread_id: str = DEFAULT_THREAD_ID) -> dict:
    return asyncio.run(run_agent_with_steps_async(user_input, thread_id))


def run_agent(user_input: str, thread_id: str = DEFAULT_THREAD_ID) -> str:
    return asyncio.run(run_agent_async(user_input, thread_id))