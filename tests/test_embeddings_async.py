
import asyncio
from rag.embeddings import get_embeddings


async def main():
    print("TEST 1: Starting async test...", flush=True)

    try:
        print("TEST 2: Loading embeddings...", flush=True)

        embeddings = get_embeddings()

        print("TEST 3: Embeddings loaded!", flush=True)

        vector = embeddings.embed_query("What is virtualization?")

        print("TEST 4: Embedding generated!", flush=True)
        print("Vector length:", len(vector), flush=True)

    except Exception as error:
        print("ERROR:", repr(error), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
