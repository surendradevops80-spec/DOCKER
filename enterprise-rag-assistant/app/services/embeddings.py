import os
import logging
import httpx

logger = logging.getLogger("rag.embeddings")


class EmbeddingError(Exception):
    pass


class AzureEmbeddingClient:
    def __init__(self):
        self.endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "").rstrip("/")
        self.api_key = os.getenv("AZURE_OPENAI_API_KEY", "")
        self.deployment = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "")
        self.api_version = os.getenv(
            "AZURE_OPENAI_API_VERSION", "2024-10-21"
        )
        self.timeout = float(os.getenv("LLM_TIMEOUT", "30"))

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not all([self.endpoint, self.api_key, self.deployment]):
            raise EmbeddingError("Azure embedding configuration incomplete")

        url = (
            f"{self.endpoint}/openai/deployments/{self.deployment}"
            f"/embeddings?api-version={self.api_version}"
        )

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    url,
                    headers={"api-key": self.api_key},
                    json={"input": texts}
                )

            response.raise_for_status()
            data = response.json()["data"]
            data.sort(key=lambda item: item["index"])
            return [item["embedding"] for item in data]

        except (httpx.HTTPError, KeyError, ValueError) as exc:
            logger.exception("Azure embedding request failed")
            raise EmbeddingError("Embedding generation failed") from exc
