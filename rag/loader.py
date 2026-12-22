import re
import sys
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader


PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Absolute path, so the loader works no matter where it is started from.
DOCUMENTS_PATH = PROJECT_ROOT / "knowledge_base" / "documents"

# Pages with less text than this (after cleaning) are dropped.
# They are usually empty pages, title slides, or scanned images.
MIN_PAGE_CHARS = 20


def clean_text(text: str) -> str:
    """Clean text extracted from a PDF page."""

    # Remove null characters that some PDFs contain
    text = text.replace("\x00", "")

    # Join words that were split by a hyphen at the end of a line
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)

    # Collapse repeated spaces and tabs
    text = re.sub(r"[ \t]+", " ", text)

    # Remove spaces around line breaks
    text = re.sub(r" ?\n ?", "\n", text)

    # Collapse 3 or more line breaks into one blank line
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def clean_documents(documents):
    """Clean every page and drop pages with almost no text."""

    cleaned = []
    dropped = 0

    for doc in documents:
        doc.page_content = clean_text(doc.page_content)

        if len(doc.page_content) < MIN_PAGE_CHARS:
            dropped += 1
            continue

        cleaned.append(doc)

    if dropped:
        print(
            f"Cleaning: dropped {dropped} empty or very short pages",
            file=sys.stderr,
            flush=True
        )

    return cleaned


def load_documents(clean: bool = True):
    """Load PDF and TXT documents from the knowledge base."""

    documents = []

    if not DOCUMENTS_PATH.exists():
        raise FileNotFoundError(
            f"Knowledge base folder not found: {DOCUMENTS_PATH}"
        )

    for file_path in sorted(DOCUMENTS_PATH.iterdir()):

        suffix = file_path.suffix.lower()

        try:
            if suffix == ".pdf":
                loader = PyPDFLoader(str(file_path))

            elif suffix == ".txt":
                loader = TextLoader(str(file_path), encoding="utf-8")

            else:
                continue

            file_documents = loader.load()

        except Exception as error:
            # One broken file must not stop the whole knowledge base.
            print(
                f"Skipping {file_path.name}: {error}",
                file=sys.stderr,
                flush=True
            )
            continue

        # Store only the file name as the source (no local folder paths),
        # so citations are clean and the database does not depend on
        # where the project is stored.
        for doc in file_documents:
            doc.metadata["source"] = file_path.name

        documents.extend(file_documents)

    if clean:
        documents = clean_documents(documents)

    return documents