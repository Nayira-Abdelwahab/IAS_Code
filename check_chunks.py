"""
Check how many chunks were created from the documents.
Run: python check_chunks.py
"""

from rag.loader import load_documents
from rag.chunking import split_documents

if __name__ == "__main__":
    docs = load_documents(clean=True)
    print(f"Total pages loaded: {len(docs)}")

    chunks = split_documents(docs)
    print(f"Total chunks created: {len(chunks)}")

    if len(chunks) == 0:
        print("\n⚠️ WARNING: No chunks created!")
        print("This usually means your PDFs are scanned images, not text.")
    elif len(chunks) < 10:
        print(f"\n⚠️ Only {len(chunks)} chunks. Check your PDFs.")
    else:
        print(f"\n✅ Good! {len(chunks)} chunks ready for embedding.")