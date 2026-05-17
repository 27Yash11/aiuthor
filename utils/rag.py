import chromadb

from sentence_transformers import (
    SentenceTransformer
)


embedding_model = SentenceTransformer(
    "all-MiniLM-L6-v2"
)

chroma_client = chromadb.PersistentClient(
    path="memory/chroma"
)

collection = chroma_client.get_or_create_collection(
    name="book_research"
)


def clear_vector_store():
    """Drop and recreate the vector collection — call this before each new book."""
    global collection

    try:
        chroma_client.delete_collection("book_research")
    except Exception:
        pass  # Collection may not exist on first run

    collection = chroma_client.get_or_create_collection(
        name="book_research"
    )


def chunk_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 100
):

    chunks = []

    start = 0

    while start < len(text):

        end = start + chunk_size

        chunk = text[start:end]

        chunks.append(chunk)

        start += chunk_size - overlap

    return chunks

def ingest_document(
    document_id: str,
    text: str
):

    chunks = chunk_text(text)

    embeddings = embedding_model.encode(
        chunks
    )

    for idx, chunk in enumerate(chunks):

        collection.add(
            ids=[f"{document_id}_{idx}"],
            documents=[chunk],
            embeddings=[
                embeddings[idx].tolist()
            ],
            metadatas=[
                {
                    "document_id": document_id
                }
            ]
        )

def retrieve_relevant_chunks(
    query: str,
    top_k: int = 5
):

    query_embedding = embedding_model.encode(
        query
    )

    results = collection.query(
        query_embeddings=[
            query_embedding.tolist()
        ],
        n_results=top_k
    )

    return results
