import logging
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import AsyncGenerator

import chromadb
import fitz  # PyMuPDF
import google.generativeai as genai
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer

from app.core.config import settings

logger = logging.getLogger(__name__)

# --- Singletons (loaded once per process) ---
_embedding_model: SentenceTransformer | None = None
_chroma_client: chromadb.ClientAPI | None = None


def get_embedding_model() -> SentenceTransformer:
    global _embedding_model
    if _embedding_model is None:
        logger.info("Loading embedding model: %s", settings.EMBEDDING_MODEL)
        _embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _embedding_model


def get_chroma_client() -> chromadb.ClientAPI:
    global _chroma_client
    if _chroma_client is None:
        Path(settings.CHROMA_PERSIST_DIR).mkdir(parents=True, exist_ok=True)
        _chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    return _chroma_client


if settings.GEMINI_API_KEY:
    genai.configure(api_key=settings.GEMINI_API_KEY)


@dataclass
class TextChunk:
    text: str
    page: int
    chunk_index: int


@dataclass
class RetrievedChunk:
    text: str
    page: int
    pdf_id: str
    pdf_name: str
    score: float


def extract_text_by_page(file_path: str) -> list[tuple[int, str]]:
    """Extracts text from every page of a PDF. Returns list of (page_number, text)."""
    pages: list[tuple[int, str]] = []
    with fitz.open(file_path) as doc:
        for i, page in enumerate(doc, start=1):
            text = page.get_text("text")
            if text.strip():
                pages.append((i, text))
    return pages


def chunk_text(pages: list[tuple[int, str]], chunk_size: int = 1000, overlap: int = 150) -> list[TextChunk]:
    """Splits page text into overlapping chunks, preserving page number metadata."""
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
    return chunks


class RAGService:
    """Handles document ingestion (chunk + embed + store) and retrieval-augmented answering."""

    def __init__(self) -> None:
        self.embedding_model = get_embedding_model()
        self.chroma_client = get_chroma_client()

    def ingest_pdf(self, file_path: str, collection_name: str) -> int:
        """Extracts, chunks, embeds and stores a PDF's content. Returns page count."""
        pages = extract_text_by_page(file_path)
        if not pages:
            raise ValueError("No extractable text was found in this PDF")

        chunks = chunk_text(pages)
        if not chunks:
            raise ValueError("PDF text could not be split into chunks")

        collection = self.chroma_client.get_or_create_collection(
            name=collection_name, metadata={"hnsw:space": "cosine"}
        )

        texts = [c.text for c in chunks]
        embeddings = self.embedding_model.encode(texts, show_progress_bar=False, convert_to_numpy=True).tolist()
        ids = [str(uuid.uuid4()) for _ in chunks]
        metadatas = [{"page": c.page, "chunk_index": c.chunk_index} for c in chunks]

        collection.add(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)

        return max(p for p, _ in pages)

    def delete_collection(self, collection_name: str) -> None:
        try:
            self.chroma_client.delete_collection(collection_name)
        except Exception:
            logger.warning("Collection %s could not be deleted (may not exist)", collection_name)

    def retrieve(
        self, query: str, collection_names: list[str], pdf_id_by_collection: dict[str, tuple[str, str]], top_k: int = 5
    ) -> list[RetrievedChunk]:
        """Queries one or more Chroma collections and returns the top_k most relevant chunks overall."""
        query_embedding = self.embedding_model.encode([query], convert_to_numpy=True).tolist()

        all_results: list[RetrievedChunk] = []
        for collection_name in collection_names:
            try:
                collection = self.chroma_client.get_collection(collection_name)
            except Exception:
                continue

            results = collection.query(query_embeddings=query_embedding, n_results=top_k)
            documents = results.get("documents", [[]])[0]
            metadatas = results.get("metadatas", [[]])[0]
            distances = results.get("distances", [[]])[0]

            pdf_id, pdf_name = pdf_id_by_collection.get(collection_name, ("", "Unknown"))

            for doc, meta, dist in zip(documents, metadatas, distances):
                all_results.append(
                    RetrievedChunk(
                        text=doc,
                        page=meta.get("page", 0),
                        pdf_id=pdf_id,
                        pdf_name=pdf_name,
                        score=1 - dist,
                    )
                )

        all_results.sort(key=lambda r: r.score, reverse=True)
        return all_results[:top_k]

    async def generate_answer(
        self,
        question: str,
        retrieved_chunks: list[RetrievedChunk],
        conversation_history: list[dict[str, str]],
    ) -> str:
        """Calls Gemini with a RAG-constrained prompt and returns the full answer text."""
        if not settings.GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY is not configured on the server")

        context_blocks = "\n\n".join(
            f"[Source: {c.pdf_name}, Page {c.page}]\n{c.text}" for c in retrieved_chunks
        )

        history_text = "\n".join(
            f"{turn['role'].capitalize()}: {turn['content']}" for turn in conversation_history[-6:]
        )

        prompt = f"""You are a helpful assistant that answers questions ONLY using the provided document excerpts.
If the answer is not contained in the excerpts, say you cannot find the answer in the uploaded documents.
Always be concise and accurate. Do not make up information.

Conversation so far:
{history_text}

Document excerpts:
{context_blocks}

Question: {question}

Answer:"""

        model = genai.GenerativeModel(settings.GEMINI_MODEL)
        response = await model.generate_content_async(prompt)
        return response.text

    async def generate_answer_stream(
        self,
        question: str,
        retrieved_chunks: list[RetrievedChunk],
        conversation_history: list[dict[str, str]],
    ) -> AsyncGenerator[str, None]:
        """Streams the Gemini response token-by-token (chunked)."""
        if not settings.GEMINI_API_KEY:
            yield "Error: GEMINI_API_KEY is not configured on the server."
            return

        context_blocks = "\n\n".join(
            f"[Source: {c.pdf_name}, Page {c.page}]\n{c.text}" for c in retrieved_chunks
        )
        history_text = "\n".join(
            f"{turn['role'].capitalize()}: {turn['content']}" for turn in conversation_history[-6:]
        )

        prompt = f"""You are a helpful assistant that answers questions ONLY using the provided document excerpts.
If the answer is not contained in the excerpts, say you cannot find the answer in the uploaded documents.
Always be concise and accurate. Do not make up information.

Conversation so far:
{history_text}

Document excerpts:
{context_blocks}

Question: {question}

Answer:"""

        try:
            model = genai.GenerativeModel(settings.GEMINI_MODEL)
            response = await model.generate_content_async(prompt, stream=True)
            async for part in response:
                if part.text:
                    yield part.text
        except Exception as e:
            error_msg = str(e)
            if "429" in error_msg or "quota" in error_msg.lower() or "ResourceExhausted" in error_msg:
                yield "⚠️ Daily API quota exceeded. The free tier allows 20 requests per day. Please try again tomorrow or upgrade your Gemini API plan at https://ai.google.dev/"
            elif "401" in error_msg or "API key" in error_msg:
                yield "⚠️ Invalid API key. Please check your GEMINI_API_KEY configuration."
            else:
                logger.error(f"Gemini API error: {error_msg}")
                yield f"⚠️ An error occurred while generating the response. Please try again later."


_rag_service: RAGService | None = None


def get_rag_service() -> RAGService:
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
