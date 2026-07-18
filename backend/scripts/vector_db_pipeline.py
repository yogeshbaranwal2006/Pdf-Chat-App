"""
STANDALONE START-TO-END VECTOR DB PIPELINE
===========================================
Demonstrates the full RAG ingestion + retrieval pipeline against a single PDF,
completely independent of the FastAPI app/database — useful for testing,
debugging, or demoing the vector DB in isolation.

Pipeline steps:
  1. Extract text from a PDF (per page)  -> PyMuPDF
  2. Chunk the text (with page metadata)  -> overlapping windows
  3. Embed each chunk                      -> sentence-transformers
  4. Store embeddings in a Chroma collection persisted to disk
  5. Embed a user query and retrieve the top-k most similar chunks
  6. (Optional) Send retrieved chunks + query to Gemini and print the answer

Usage:
  cd backend
  pip install -r requirements.txt

  # Ingest a PDF and ask a question (uses GEMINI_API_KEY from backend/.env if set):
  python scripts/vector_db_pipeline.py ingest-and-ask /path/to/file.pdf "What is this document about?"

  # Just ingest (build/refresh the vector store) without asking a question:
  python scripts/vector_db_pipeline.py ingest /path/to/file.pdf

  # Just query an already-ingested PDF's collection:
  python scripts/vector_db_pipeline.py query /path/to/file.pdf "What is the refund policy?"

Notes:
  - Each PDF gets its own Chroma collection, named after the PDF's file stem
    (e.g. "report.pdf" -> collection "demo_report"). Re-running `ingest` on the
    same file will add duplicate chunks; delete the persisted store directory
    (default: ./chroma_store_standalone) to start fresh if needed.
  - This script does NOT touch Postgres or the FastAPI app — it's a pure
    "PDF -> vectors -> answer" pipeline for testing the AI layer end to end.
"""
import argparse
import os
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path

import chromadb
import fitz  # PyMuPDF
from chromadb.config import Settings as ChromaSettings
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

# Load backend/.env if present, so GEMINI_API_KEY / EMBEDDING_MODEL are picked up
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

PERSIST_DIR = os.getenv("STANDALONE_CHROMA_DIR", "./chroma_store_standalone")
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
TOP_K = 5


@dataclass
class TextChunk:
    text: str
    page: int
    chunk_index: int


@dataclass
class RetrievedChunk:
    text: str
    page: int
    score: float


# --------------------------- STEP 1: EXTRACT ---------------------------

def extract_text_by_page(file_path: str) -> list[tuple[int, str]]:
    print(f"[1/5] Extracting text from: {file_path}")
    pages: list[tuple[int, str]] = []
    with fitz.open(file_path) as doc:
        for i, page in enumerate(doc, start=1):
            text = page.get_text("text")
            if text.strip():
                pages.append((i, text))
    print(f"      -> extracted text from {len(pages)} non-empty page(s)")
    return pages


# --------------------------- STEP 2: CHUNK ---------------------------

def chunk_text(pages: list[tuple[int, str]], chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[TextChunk]:
    print("[2/5] Chunking text (overlapping windows, page-tagged)")
    chunks: list[TextChunk] = []
    chunk_index = 0
    for page_num, text in pages:
        start = 0
        text_len = len(text)
        if text_len <= chunk_size:
            chunks.append(TextChunk(text=text.strip(), page=page_num, chunk_index=chunk_index))
            chunk_index += 1
            continue
        while start < text_len:
            end = min(start + chunk_size, text_len)
            chunk_str = text[start:end].strip()
            if chunk_str:
                chunks.append(TextChunk(text=chunk_str, page=page_num, chunk_index=chunk_index))
                chunk_index += 1
            if end == text_len:
                break
            start = end - overlap
    print(f"      -> produced {len(chunks)} chunk(s)")
    return chunks


# --------------------------- STEP 3 + 4: EMBED + STORE ---------------------------

def get_collection_name(file_path: str) -> str:
    stem = Path(file_path).stem.lower().replace(" ", "_").replace("-", "_")
    safe_stem = "".join(c for c in stem if c.isalnum() or c == "_") or "document"
    return f"demo_{safe_stem}"[:63]


def embed_and_store(chunks: list[TextChunk], collection_name: str) -> None:
    print(f"[3/5] Loading embedding model: {EMBEDDING_MODEL_NAME}")
    model = SentenceTransformer(EMBEDDING_MODEL_NAME)

    print(f"[4/5] Embedding {len(chunks)} chunk(s) and storing in Chroma collection '{collection_name}'")
    Path(PERSIST_DIR).mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=PERSIST_DIR, settings=ChromaSettings(anonymized_telemetry=False))
    collection = client.get_or_create_collection(name=collection_name, metadata={"hnsw:space": "cosine"})

    texts = [c.text for c in chunks]
    embeddings = model.encode(texts, show_progress_bar=True, convert_to_numpy=True).tolist()
    ids = [str(uuid.uuid4()) for _ in chunks]
    metadatas = [{"page": c.page, "chunk_index": c.chunk_index} for c in chunks]

    collection.add(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)
    print(f"      -> stored. Collection now has {collection.count()} total vectors.")


# --------------------------- STEP 5: RETRIEVE ---------------------------

def retrieve(query: str, collection_name: str, top_k: int = TOP_K) -> list[RetrievedChunk]:
    print(f"[5/5] Embedding query and retrieving top {top_k} chunk(s) from '{collection_name}'")
    model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    client = chromadb.PersistentClient(path=PERSIST_DIR, settings=ChromaSettings(anonymized_telemetry=False))

    try:
        collection = client.get_collection(collection_name)
    except Exception:
        print(f"      -> ERROR: collection '{collection_name}' does not exist yet. Run 'ingest' first.")
        return []

    query_embedding = model.encode([query], convert_to_numpy=True).tolist()
    results = collection.query(query_embeddings=query_embedding, n_results=top_k)

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    retrieved = [
        RetrievedChunk(text=doc, page=meta.get("page", 0), score=1 - dist)
        for doc, meta, dist in zip(documents, metadatas, distances)
    ]
    for i, r in enumerate(retrieved, start=1):
        preview = r.text[:120].replace("\n", " ")
        print(f"      [{i}] page {r.page} | score {r.score:.3f} | {preview}...")
    return retrieved


# --------------------------- OPTIONAL: GEMINI ANSWER ---------------------------

def generate_answer(question: str, retrieved: list[RetrievedChunk]) -> str:
    if not GEMINI_API_KEY:
        return "(Skipping LLM step — GEMINI_API_KEY is not set in backend/.env)"

    import google.generativeai as genai

    genai.configure(api_key=GEMINI_API_KEY)
    context = "\n\n".join(f"[Page {r.page}]\n{r.text}" for r in retrieved)
    prompt = f"""Answer ONLY using the excerpts below. If the answer isn't in them, say so.

Excerpts:
{context}

Question: {question}

Answer:"""
    model = genai.GenerativeModel(GEMINI_MODEL)
    response = model.generate_content(prompt)
    return response.text


# --------------------------- CLI ---------------------------

def cmd_ingest(pdf_path: str) -> str:
    pages = extract_text_by_page(pdf_path)
    if not pages:
        print("ERROR: no extractable text found in this PDF.")
        sys.exit(1)
    chunks = chunk_text(pages)
    collection_name = get_collection_name(pdf_path)
    embed_and_store(chunks, collection_name)
    return collection_name


def cmd_query(pdf_path: str, question: str) -> list[RetrievedChunk]:
    collection_name = get_collection_name(pdf_path)
    return retrieve(question, collection_name)


def main() -> None:
    parser = argparse.ArgumentParser(description="Standalone start-to-end vector DB pipeline")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_ingest = subparsers.add_parser("ingest", help="Extract, chunk, embed and store a PDF")
    p_ingest.add_argument("pdf_path")

    p_query = subparsers.add_parser("query", help="Query an already-ingested PDF")
    p_query.add_argument("pdf_path")
    p_query.add_argument("question")

    p_full = subparsers.add_parser("ingest-and-ask", help="Ingest a PDF then immediately ask a question")
    p_full.add_argument("pdf_path")
    p_full.add_argument("question")

    args = parser.parse_args()

    if args.command == "ingest":
        cmd_ingest(args.pdf_path)
        print("\nDone. Run 'query' with the same PDF path to ask questions against it.")

    elif args.command == "query":
        retrieved = cmd_query(args.pdf_path, args.question)
        if retrieved:
            print("\n=== ANSWER ===")
            print(generate_answer(args.question, retrieved))

    elif args.command == "ingest-and-ask":
        cmd_ingest(args.pdf_path)
        retrieved = cmd_query(args.pdf_path, args.question)
        if retrieved:
            print("\n=== ANSWER ===")
            print(generate_answer(args.question, retrieved))


if __name__ == "__main__":
    main()
