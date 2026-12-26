import logging

from app.services.embeddings import AzureEmbeddingClient
from app.services.vector_store import VectorStore

logger = logging.getLogger("rag.advanced_retriever")


class AdvancedRetriever:
    def __init__(self):
        self.embeddings = AzureEmbeddingClient()
        self.store = VectorStore()

    async def index_document(self, document_name: str, chunks: list[str]):
        vectors = await self.embeddings.embed(chunks)
        return self.store.upsert_chunks(document_name, chunks, vectors)

    async def search(
        self,
        question: str,
        top_k: int = 5,
        document_name: str | None = None
    ):
        vectors = await self.embeddings.embed([question])
        return self.store.search(
            vectors[0],
            limit=top_k,
            document_name=document_name
        )

    def delete_document(self, document_name: str):
        self.store.delete_document(document_name)
