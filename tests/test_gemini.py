
import os
import asyncio

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    google_api_key=os.getenv("GOOGLE_API_KEY")
)


async def main():
    print("Sending direct request to Gemini...", flush=True)

    try:
        response = await asyncio.wait_for(
            llm.ainvoke("Explain Artificial Intelligence in two simple sentences."),
            timeout=60
        )

        print("\nGemini response:", flush=True)
        print(response.content, flush=True)

    except asyncio.TimeoutError:
        print("ERROR: Gemini request timed out after 60 seconds.", flush=True)

    except Exception as error:
        print("GEMINI ERROR:", repr(error), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
