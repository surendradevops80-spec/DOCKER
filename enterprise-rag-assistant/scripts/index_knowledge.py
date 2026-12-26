import sys
import asyncio
import logging
import inspect
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

from app.chunker import split_into_chunks
from app.services.embeddings import AzureEmbeddingClient
from app.services.vector_store import VectorStore

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("rag.indexer")

KNOWLEDGE_DIR = ROOT / "knowledge"
BATCH_SIZE = 32


async def resolve(value):
    if inspect.isawaitable(value):
        return await value
    return value


async def main():
    if not KNOWLEDGE_DIR.exists():
        raise RuntimeError("Knowledge directory does not exist")

    files = sorted(
        p for p in KNOWLEDGE_DIR.rglob("*")
        if p.is_file() and p.suffix.lower() in {".txt", ".md"}
    )

    if not files:
        raise RuntimeError("No TXT or MD knowledge documents found")

    embedding_client = AzureEmbeddingClient()
    vector_store = VectorStore()

    total_chunks = 0

    for file_path in files:
        text = file_path.read_text(
            encoding="utf-8",
            errors="replace"
        ).strip()

        if not text:
            logger.warning("Skipping empty document: %s", file_path.name)
            continue

        chunks = split_into_chunks(text)

        if not chunks:
            continue

        logger.info(
            "Indexing document=%s chunks=%s",
            file_path.name,
            len(chunks)
        )

        for offset in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[offset:offset + BATCH_SIZE]

            vectors = await embedding_client.embed(batch)

            if len(vectors) != len(batch):
                raise RuntimeError(
                    f"Embedding count mismatch for {file_path.name}"
                )

            await resolve(
                vector_store.ensure_collection(len(vectors[0]))
            )

            await resolve(
                vector_store.upsert_chunks(
                    document_name=file_path.name,
                    chunks=batch,
                    vectors=vectors,
                    chunk_offset=offset
                )
            )

            total_chunks += len(batch)

    logger.info(
        "INDEXING COMPLETED documents=%s chunks=%s",
        len(files),
        total_chunks
    )


if __name__ == "__main__":
    asyncio.run(main())
