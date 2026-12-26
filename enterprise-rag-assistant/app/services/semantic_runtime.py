import inspect
import logging

from dotenv import load_dotenv

from app.services.embeddings import AzureEmbeddingClient
from app.services.vector_store import VectorStore

load_dotenv()

logger = logging.getLogger("rag.semantic")

_embedding_client = None
_vector_store = None


def get_services():
    global _embedding_client, _vector_store

    if _embedding_client is None:
        _embedding_client = AzureEmbeddingClient()

    if _vector_store is None:
        _vector_store = VectorStore()

    return _embedding_client, _vector_store


async def semantic_search(question: str, top_k: int = 5) -> list:
    embeddings, vector_store = get_services()

    vectors = await embeddings.embed([question])
    if not vectors or not vectors[0]:
        return []

    vector = vectors[0]

    result = vector_store.ensure_collection(len(vector))
    if inspect.isawaitable(result):
        await result

    matches = vector_store.search(vector, limit=top_k)
    if inspect.isawaitable(matches):
        matches = await matches

    if hasattr(matches, "points"):
        matches = matches.points

    sources = []

    for point in matches or []:
        if isinstance(point, dict):
            payload = point.get("payload") or {}
            score = point.get("score")
        else:
            payload = getattr(point, "payload", None) or {}
            score = getattr(point, "score", None)

        content = payload.get("content")
        if not content:
            continue

        sources.append({
            "source": payload.get("document_name")
                      or payload.get("source", "unknown"),
            "chunk_id": payload.get("chunk_id"),
            "content": content,
            "score": score,
        })

    logger.info(
        "semantic_search_completed",
        extra={
            "top_k": top_k,
            "results": len(sources),
        },
    )

    return sources
