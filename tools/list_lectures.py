from pydantic import BaseModel
from langchain_core.tools import tool

from rag.retriever import get_available_lectures


class NoInput(BaseModel):
    """This tool does not need any input."""


@tool(args_schema=NoInput)
def list_available_lectures() -> str:
    """
    List the lecture files available in the study materials and how many there are.
    Use this to know the real number of lectures, or to get the exact file name
    before searching one specific lecture.
    """

    try:
        lectures = get_available_lectures()

        if not lectures:
            return "No lectures were found in the study materials."

        names = "\n".join(f"- {name}" for name in lectures)

        return f"Available lectures ({len(lectures)}):\n{names}"

    except Exception as error:
        return f"Could not list the lectures: {str(error)}"