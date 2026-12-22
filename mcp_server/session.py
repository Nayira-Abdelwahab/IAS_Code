"""
Keep ONE MCP session open for the whole application,
instead of starting a new server process for every question.
"""

import asyncio
import threading
from contextlib import AsyncExitStack

from mcp_server.client import get_mcp_tools


# One event loop that stays alive in a background thread
_loop = asyncio.new_event_loop()
threading.Thread(target=_loop.run_forever, daemon=True).start()

_task = None    # the task that holds the connection open
_ready = None   # receives the tools once the server is connected


async def _keep_session(ready):
    try:
        async with AsyncExitStack() as stack:
            ready.set_result(await get_mcp_tools(stack))
            await asyncio.Event().wait()   # stay open until cancelled
    except Exception as error:
        if ready.done():
            raise
        ready.set_exception(error)


async def get_shared_tools():
    """Connect on the first call, then reuse the same tools."""
    global _task, _ready

    if _task is None or _task.done():
        _ready = _loop.create_future()
        _task = _loop.create_task(_keep_session(_ready))

    return await asyncio.shield(_ready)


async def _close():
    global _task

    if _task is not None:
        _task.cancel()
        await asyncio.wait([_task])
        _task = None


def run_in_session_loop(coroutine):
    """Run async code on the loop that owns the MCP session."""
    return asyncio.run_coroutine_threadsafe(coroutine, _loop).result()


def restart_session():
    """Close the server; the next question starts a fresh one."""
    run_in_session_loop(_close())