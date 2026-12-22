
import asyncio

from tools.study_search import search_study_material


async def main():

    print("TEST 1: Starting search in a separate thread...", flush=True)

    try:
        result = await asyncio.wait_for(
            asyncio.to_thread(
                search_study_material.invoke,
                {
                    "question": "What is virtualization?",
                    "lecture_name": "Cloud Computing Lec6.pdf"
                }
            ),
            timeout=90
        )

        print("\nTEST 2: Search completed!", flush=True)
        print(result, flush=True)

    except asyncio.TimeoutError:
        print("ERROR: Search timed out after 90 seconds.", flush=True)

    except Exception as error:
        print("SEARCH ERROR:", repr(error), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
