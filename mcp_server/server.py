import asyncio
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from mcp.server.fastmcp import FastMCP

from tools.calculator import calculate_study_time, calculate_days_until_exam
from tools.study_planner import create_study_plan
from tools.study_search import search_study_material
from tools.list_lectures import list_available_lectures

from rag.retriever import initialize_embeddings


# ==========================================
# CREATE MCP SERVER
# ==========================================

mcp = FastMCP("Smart Study Assistant")


# ==========================================
# PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_FILE = PROJECT_ROOT / "mcp_debug.log"


# ==========================================
# DEBUG LOGGER
# ==========================================

def debug_log(message):
    """Write debug messages to a log file."""

    with open(LOG_FILE, "a", encoding="utf-8") as file:
        file.write(
            f"{datetime.now()} - {message}\n"
        )
        file.flush()


def log_tool_start(tool_name):
    """Record the start time of a tool."""

    debug_log(f"TOOL START: {tool_name}")

    return time.perf_counter()


def log_tool_end(tool_name, start_time):
    """Calculate and record the execution time of a tool."""

    elapsed = time.perf_counter() - start_time

    debug_log(
        f"TOOL END: {tool_name} | "
        f"Execution time: {elapsed:.4f} seconds"
    )

    return elapsed


# ==========================================
# SHARED TOOL RUNNER
# ==========================================

def run_tool(tool_name, tool_object, arguments):
    """
    Run one of the LangChain tools from /tools with logging.

    Invalid input or a tool failure is returned to the agent as a clear
    error message (instead of crashing), so the agent can fix the input
    or explain the problem to the student.
    """

    start_time = log_tool_start(tool_name)

    try:
        return tool_object.invoke(arguments)

    except Exception as error:
        debug_log(f"{tool_name} ERROR: {repr(error)}")

        return (
            f"Error in {tool_name}: the input was invalid or the tool "
            f"failed. Details: {error}"
        )

    finally:
        log_tool_end(tool_name, start_time)


# ==========================================
# TOOL 1: SEARCH STUDY MATERIAL (RAG)
# ==========================================

@mcp.tool()
async def search_study_material_mcp(
    question: str,
    lecture_name: str = ""
) -> str:
    """Search uploaded study materials and return relevant content with sources."""

    return await asyncio.to_thread(
        run_tool,
        "search_study_material_mcp",
        search_study_material,
        {
            "question": question,
            "lecture_name": lecture_name if lecture_name else None
        }
    )


# ==========================================
# TOOL 2: LIST AVAILABLE LECTURES
# ==========================================

@mcp.tool()
async def list_available_lectures_mcp() -> str:
    """List the lecture files in the study materials and how many there are."""

    return await asyncio.to_thread(
        run_tool,
        "list_available_lectures_mcp",
        list_available_lectures,
        {}
    )


# ==========================================
# TOOL 3: CALCULATE STUDY TIME
# ==========================================

@mcp.tool()
def calculate_study_time_mcp(
    hours_per_day: float,
    number_of_days: int
) -> str:
    """Calculate the total available study hours."""

    return run_tool(
        "calculate_study_time_mcp",
        calculate_study_time,
        {
            "hours_per_day": hours_per_day,
            "number_of_days": number_of_days
        }
    )


# ==========================================
# TOOL 4: DAYS UNTIL THE EXAM
# ==========================================

@mcp.tool()
def calculate_days_until_exam_mcp(
    exam_date: str,
    excluded_weekdays: Optional[list[str]] = None
) -> str:
    """
    Calculate how many study days are available from today until the exam.
    exam_date must be YYYY-MM-DD. excluded_weekdays is an optional list of
    weekday names the student will not study, for example ["Friday"].
    """

    return run_tool(
        "calculate_days_until_exam_mcp",
        calculate_days_until_exam,
        {
            "exam_date": exam_date,
            "excluded_weekdays": excluded_weekdays or []
        }
    )


# ==========================================
# TOOL 5: CREATE STUDY PLAN
# ==========================================

@mcp.tool()
def create_study_plan_mcp(
    number_of_lectures: int,
    number_of_days: int,
    hours_per_day: float,
    revision_percentage: int = 20
) -> str:
    """Create a study plan with daily lecture distribution and revision time."""

    return run_tool(
        "create_study_plan_mcp",
        create_study_plan,
        {
            "number_of_lectures": number_of_lectures,
            "number_of_days": number_of_days,
            "hours_per_day": hours_per_day,
            "revision_percentage": revision_percentage
        }
    )


# ==========================================
# RUN MCP SERVER
# ==========================================

if __name__ == "__main__":

    debug_log("SERVER: Starting MCP server...")

    try:
        # Load the embedding model once before accepting MCP requests.
        initialize_embeddings()

        debug_log("SERVER: Embedding model is ready")
        debug_log("SERVER: MCP server is ready")

        mcp.run(transport="stdio")

    except Exception as error:
        debug_log(f"SERVER STARTUP ERROR: {repr(error)}")
        raise