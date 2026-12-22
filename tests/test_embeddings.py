
from rag.embeddings import get_embeddings

embeddings = get_embeddings()

text = "Virtualization is the foundation of cloud computing."

vector = embeddings.embed_query(text)

print("Embedding created successfully!")
print("Vector length:", len(vector))
print("First 10 values:", vector[:10])
