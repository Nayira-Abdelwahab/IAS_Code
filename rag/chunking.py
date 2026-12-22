
from langchain_text_splitters import RecursiveCharacterTextSplitter
from rag.loader import load_documents


def split_documents(documents):
    """
    Split documents into chunks while preserving
    source filename and page metadata.
    """

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", " ", ""]
    )

    chunks = text_splitter.split_documents(documents)

    return chunks


if __name__ == "__main__":

    documents = load_documents()

    chunks = split_documents(documents)

    print("Total pages loaded:", len(documents))
    print("Total chunks created:", len(chunks))

    print("\nAvailable lectures:")

    lecture_names = sorted({
        doc.metadata.get("source", "").split("\\")[-1]
        for doc in documents
    })

    for lecture in lecture_names:
        print("-", lecture)

    print("\nFirst 3 chunks:")

    for i, chunk in enumerate(chunks[:3]):

        print(f"\nChunk {i + 1}")
        print("Source:", chunk.metadata.get("source"))
        print("Page:", chunk.metadata.get("page"))
        print("Content:", chunk.page_content[:300])
