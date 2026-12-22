from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field
from langchain_core.tools import tool

from rag.retriever import search_documents


# Number of chunks retrieved per search (k)
TOP_K = 3


class StudySearchInput(BaseModel):
    question: str = Field(
        min_length=3,
        max_length=1000,
        description="The academic question to search for in the study materials"
    )

    lecture_name: Optional[str] = Field(
        default=None,
        description="Exact PDF lecture filename. Leave empty to search all lectures."
    )


@tool(args_schema=StudySearchInput)
def search_study_material(
    question: str,
    lecture_name: Optional[str] = None
) -> str:
    """
    Search the uploaded study materials to find relevant information.
    Can search all lectures or one specific lecture.
    Returns relevant text with its source filename and page number.
    Always mention the source file and page in the final answer.
    """

    try:
        results = search_documents(
            question=question,
            lecture_name=lecture_name,
            k=TOP_K
        )

        if not results:
            return "No relevant information was found in the study materials."

        formatted_results = []

        for index, doc in enumerate(results, start=1):
            source = Path(doc.metadata.get("source", "Unknown source")).name

            # Convert zero-based PDF page index to normal page numbering
            raw_page = doc.metadata.get("page")
            page = raw_page + 1 if isinstance(raw_page, int) else "unknown"

            formatted_results.append(
                f"Result {index}\n"
                f"Source: {source}\n"
                f"Page: {page}\n"
                f"Content:\n{doc.page_content}"
            )

        return "\n\n".join(formatted_results)

    except ValueError as error:
        # Usually: the lecture file name does not exist
        return (
            f"{error}. Use the list_available_lectures tool to see "
            "the exact file names."
        )

    except Exception as error:
        return f"Study material search failed: {str(error)}"