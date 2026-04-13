"""
PharmaOps Intelligence -- Embedding Service
Generates dense vector embeddings via Ollama (nomic-embed-text).
Production-only. No mocks.
"""
from typing import List
from loguru import logger
import ollama as ollama_lib

from config import get_settings


class EmbeddingService:
    """Embedding service using Ollama (nomic-embed-text, 768-dim)."""

    def __init__(self):
        self.settings = get_settings()
        self.client = ollama_lib.AsyncClient(host=self.settings.ollama_url)

    async def embed_text(self, text: str) -> List[float]:
        """Generate embedding for a single text."""
        response = await self.client.embeddings(
            model=self.settings.embedding_model,
            prompt=text,
        )
        return response["embedding"]

    async def embed_query(self, query: str) -> List[float]:
        """Generate embedding for a search query.
        nomic-embed-text requires 'search_query: ' prefix for queries.
        """
        return await self.embed_text(f"search_query: {query}")

    async def embed_document(self, text: str) -> List[float]:
        """Generate embedding for a document chunk.
        nomic-embed-text requires 'search_document: ' prefix for documents.
        """
        return await self.embed_text(f"search_document: {text}")

    async def embed_chunks(self, chunks: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple document chunks."""
        embeddings = []
        for chunk in chunks:
            emb = await self.embed_document(chunk)
            embeddings.append(emb)
        return embeddings

    async def health_check(self) -> dict:
        """Check embedding service health."""
        try:
            test = await self.embed_text("health check")
            return {"status": "up", "model": self.settings.embedding_model, "dim": len(test)}
        except Exception as e:
            return {"status": "down", "error": str(e)}
