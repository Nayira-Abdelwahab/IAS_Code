import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader, TextLoader

from rag.loader import load_documents, clean_documents
from rag.chunking import split_documents
from rag.embeddings import get_embeddings


COLLECTION_NAME = "study_materials"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEBUG_LOG = PROJECT_ROOT / "mcp_debug.log"

load_dotenv(PROJECT_ROOT / ".env")

DB_PATH = str(PROJECT_ROOT / "knowledge_base" / "chroma_db")

# Optional relevance threshold
_max_distance = os.getenv("RAG_MAX_DISTANCE")
MAX_DISTANCE = float(_max_distance) if _max_distance else None

# Cached objects
_embeddings = None
_vector_store = None


# ==========================================
# DEBUG LOG
# ==========================================

def debug_log(message):
    """Write debugging messages to the log file."""

    with open(DEBUG_LOG, "a", encoding="utf-8") as file:
        file.write(f"{message}\n")
        file.flush()


# ==========================================
# INITIALIZE EMBEDDINGS
# ==========================================

def initialize_embeddings():
    """Load and cache the embedding model."""

    global _embeddings

    if _embeddings is None:

        debug_log("RAG: Loading embedding model...")

        print(
            "Loading embedding model...",
            file=sys.stderr,
            flush=True
        )

        _embeddings = get_embeddings()

        debug_log("RAG: Embedding model loaded successfully")

        print(
            "Embedding model loaded successfully!",
            file=sys.stderr,
            flush=True
        )

    return _embeddings


# ==========================================
# CREATE VECTOR STORE
# ==========================================

def create_vector_store():
    """Load, split, embed, and store all study documents."""

    global _vector_store

    print("Loading documents...", file=sys.stderr, flush=True)

    documents = load_documents()

    print("Splitting documents into chunks...", file=sys.stderr, flush=True)

    chunks = split_documents(documents)

    if not chunks:
        raise ValueError("No valid documents found.")

    print("Loading embedding model...", file=sys.stderr, flush=True)

    embeddings = initialize_embeddings()

    # Delete the old collection before rebuilding
    try:
        Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=embeddings,
            persist_directory=DB_PATH
        ).delete_collection()

        debug_log("RAG: Old collection deleted before rebuilding")

    except Exception as error:
        debug_log(f"RAG: Could not delete old collection: {error!r}")

    print("Creating ChromaDB vector store...", file=sys.stderr, flush=True)

    _vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=DB_PATH
    )

    print("Vector store created successfully!", file=sys.stderr, flush=True)
    print("Total chunks stored:", len(chunks), file=sys.stderr, flush=True)

    return _vector_store


# ==========================================
# GET VECTOR STORE
# ==========================================

def get_vector_store():
    """Load and return the existing ChromaDB vector store."""

    global _vector_store

    if _vector_store is None:

        debug_log("RAG: Opening vector store")

        _vector_store = Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=initialize_embeddings(),
            persist_directory=DB_PATH
        )

        debug_log("RAG: Vector store opened successfully")

    return _vector_store


# ==========================================
# GET AVAILABLE LECTURES
# ==========================================

def _lecture_sources(vector_store):
    """Map each lecture file name to its source."""

    data = vector_store.get(include=["metadatas"])

    sources = {}

    for metadata in data["metadatas"]:

        if not metadata:
            continue

        source = metadata.get("source")

        if source:
            sources[Path(source).name] = source

    return sources


def get_available_lectures():
    """Return the names of all available lectures."""

    debug_log("RAG: Getting available lectures")

    lectures = sorted(_lecture_sources(get_vector_store()))

    debug_log(f"RAG: {len(lectures)} lectures found")

    return lectures


# ==========================================
# ADD NEW LECTURE (NEW)
# ==========================================

def add_lecture(file_path):
    """
    Load, clean, split, and add a new lecture
    without deleting the existing collection.
    """

    file_path = Path(file_path)

    # Check file existence
    if not file_path.is_file():
        raise FileNotFoundError("Lecture file not found.")

    # Check file extension
    suffix = file_path.suffix.lower()

    if suffix not in [".pdf", ".txt"]:
        raise ValueError("Only PDF and TXT files are supported.")

    # Get existing vector store
    vector_store = get_vector_store()

    # Prevent duplicate lecture names
    existing_lectures = get_available_lectures()

    if file_path.name in existing_lectures:
        raise ValueError("This lecture already exists.")

    debug_log(f"RAG: Adding new lecture: {file_path.name}")

    # Load PDF or TXT
    if suffix == ".pdf":
        loader = PyPDFLoader(str(file_path))

    else:
        loader = TextLoader(
            str(file_path),
            encoding="utf-8"
        )

    documents = loader.load()

    # Save the lecture name in metadata
    for doc in documents:
        doc.metadata["source"] = file_path.name

    # Clean documents
    documents = clean_documents(documents)

    if not documents:
        raise ValueError("The lecture contains no readable text.")

    # Split documents into chunks
    chunks = split_documents(documents)

    if not chunks:
        raise ValueError("No valid chunks were created.")

    # Add new chunks without deleting old data
    vector_store.add_documents(chunks)

    debug_log(
        f"RAG: Lecture {file_path.name} added successfully. "
        f"Chunks: {len(chunks)}"
    )

    return len(chunks)


# ==========================================
# SEARCH DOCUMENTS
# ==========================================

def search_documents(
    question: str,
    lecture_name: str = None,
    k: int = 3
):
    """Search for relevant document chunks."""

    debug_log("RAG SEARCH: Starting search_documents")

    vector_store = get_vector_store()

    search_filter = None

    if lecture_name:

        sources = _lecture_sources(vector_store)

        if lecture_name not in sources:
            raise ValueError(f"Lecture not found: {lecture_name}")

        search_filter = {"source": sources[lecture_name]}

    print(
        "SEARCH: Running similarity search...",
        file=sys.stderr,
        flush=True
    )

    scored_results = vector_store.similarity_search_with_score(
        question,
        k=k,
        filter=search_filter
    )

    results = []

    for doc, distance in scored_results:

        debug_log(
            f"RAG SEARCH: distance={distance:.4f} "
            f"source={Path(doc.metadata.get('source', '?')).name} "
            f"page={doc.metadata.get('page')}"
        )

        if MAX_DISTANCE is not None and distance > MAX_DISTANCE:
            continue

        results.append(doc)

    debug_log(f"RAG SEARCH: {len(results)} results returned")

    return results