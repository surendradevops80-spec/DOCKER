import os
import logging
import hashlib
from uuid import uuid5, NAMESPACE_URL

from qdrant_client import QdrantClient, models

logger = logging.getLogger("rag.vector")

class VectorStore:
    def __init__(self):
        self.url = os.getenv("QDRANT_URL", "http://localhost:6333")
        self.api_key = os.getenv("QDRANT_API_KEY") or None
        self.collection = os.getenv(
            "QDRANT_COLLECTION", "enterprise_knowledge"
        )
        self.client = QdrantClient(
            url=self.url,
            api_key=self.api_key,
            timeout=10
        )

    def ensure_collection(self, vector_size: int):
        existing = [
            item.name for item in self.client.get_collections().collections
        ]

        if self.collection not in existing:
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=models.VectorParams(
                    size=vector_size,
                    distance=models.Distance.COSINE
                )
            )
            logger.info("Created Qdrant collection %s", self.collection)

    def upsert_chunks(
        self,
        document_name: str,
        chunks: list[str],
        vectors: list[list[float]],
        chunk_offset: int = 0
    ):
        if len(chunks) != len(vectors):
            raise ValueError("Chunks and vectors count mismatch")

        if not vectors:
            return 0

        self.ensure_collection(len(vectors[0]))

        points = []
        for index, (chunk, vector) in enumerate(zip(chunks, vectors)):
            identity = f"{document_name}:{chunk_offset + index}"
            point_id = str(uuid5(NAMESPACE_URL, identity))

            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=vector,
                    payload={
                        "document_name": document_name,
                        "chunk_id": chunk_offset + index,
                        "content": chunk,
                        "content_hash": hashlib.sha256(
                            chunk.encode()
                        ).hexdigest()
                    }
                )
            )

        self.client.upsert(
            collection_name=self.collection,
            points=points,
            wait=True
        )
        return len(points)

    def search(
        self,
        vector: list[float],
        limit: int = 5,
        document_name: str | None = None
    ):
        query_filter = None

        if document_name:
            query_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="document_name",
                        match=models.MatchValue(value=document_name)
                    )
                ]
            )

        results = self.client.query_points(
            collection_name=self.collection,
            query=vector,
            query_filter=query_filter,
            limit=limit,
            with_payload=True
        )

        return [
            {
                "content": item.payload.get("content", ""),
                "source": item.payload.get("document_name", ""),
                "chunk_id": item.payload.get("chunk_id", 0),
                "score": item.score
            }
            for item in results.points
        ]

    def delete_document(self, document_name: str):
        self.client.delete(
            collection_name=self.collection,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_name",
                            match=models.MatchValue(value=document_name)
                        )
                    ]
                )
            ),
            wait=True
        )
