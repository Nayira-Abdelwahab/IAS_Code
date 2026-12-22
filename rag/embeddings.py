import os
import sys

from langchain_huggingface import HuggingFaceEmbeddings


DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def _create_embeddings(model_name: str, local_files_only: bool):
    return HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs={
            "device": "cpu",
            "local_files_only": local_files_only
        },
        encode_kwargs={
            "normalize_embeddings": True
        }
    )


def get_embeddings():
    """
    Load the embedding model.

    The model name can be changed with EMBEDDING_MODEL in .env
    (for example a multilingual model if the lectures are in Arabic).
    It is loaded from the local cache first (fast, works offline).
    If it is not cached yet (first run on a new computer), it is
    downloaded once.
    """

    model_name = os.getenv("EMBEDDING_MODEL", DEFAULT_MODEL)

    try:
        return _create_embeddings(model_name, local_files_only=True)

    except Exception:
        print(
            f"Embedding model '{model_name}' is not cached. "
            "Downloading it (needs internet, first run only)...",
            file=sys.stderr,
            flush=True
        )

        return _create_embeddings(model_name, local_files_only=False)