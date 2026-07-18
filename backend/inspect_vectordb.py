"""
Vector DB inspector — lists every ChromaDB collection (one per uploaded PDF) with its
chunk count and a sample of stored text + metadata. Useful for verifying that PDF
ingestion (chunking + embeddings) actually worked.

Run from the backend/ directory:
    python inspect_vectordb.py                # list all collections + counts
    python inspect_vectordb.py <collection>    # show sample chunks from one collection

Inside Docker:
    docker compose exec backend python inspect_vectordb.py
"""
import sys

from app.services.rag_service import get_chroma_client


def list_collections():
    client = get_chroma_client()
    collections = client.list_collections()

    if not collections:
        print("No collections found yet — upload a PDF first.")
        return

    print(f"{'Collection name':<60} {'Chunks':>8}")
    print("-" * 70)
    for col in collections:
        collection = client.get_collection(col.name)
        print(f"{col.name:<60} {collection.count():>8}")


def show_collection(name: str, limit: int = 5):
    client = get_chroma_client()
    try:
        collection = client.get_collection(name)
    except Exception:
        print(f"Collection '{name}' not found.")
        return

    result = collection.get(limit=limit, include=["documents", "metadatas"])
    print(f"Collection: {name}  (total chunks: {collection.count()})\n")
    for i, (doc, meta) in enumerate(zip(result["documents"], result["metadatas"]), start=1):
        print(f"--- Chunk {i} | page {meta.get('page')} | chunk_index {meta.get('chunk_index')} ---")
        print(doc[:300].strip())
        print()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        show_collection(sys.argv[1])
    else:
        list_collections()
