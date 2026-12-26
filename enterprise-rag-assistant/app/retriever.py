from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.chunker import split_into_chunks


class KnowledgeRetriever:

    def __init__(
        self,
        knowledge_dir,
        chunk_size=180,
        overlap=40
    ):

        self.knowledge_dir = Path(knowledge_dir)
        self.chunk_size = chunk_size
        self.overlap = overlap

        self.documents = []
        self.chunks = []

        self.vectorizer = None
        self.document_vectors = None

        self.load_documents()
        self.build_index()

    def load_documents(self):

        self.documents = []
        self.chunks = []

        if not self.knowledge_dir.exists():
            raise FileNotFoundError(
                f"Knowledge directory not found: {self.knowledge_dir}"
            )

        for file_path in sorted(self.knowledge_dir.rglob("*")):

            if not file_path.is_file():
                continue

            if file_path.suffix.lower() not in [".md", ".txt"]:
                continue

            content = file_path.read_text(
                encoding="utf-8",
                errors="replace"
            )

            if not content.strip():
                continue

            self.documents.append(file_path.name)

            document_chunks = split_into_chunks(
                content,
                self.chunk_size,
                self.overlap
            )

            for index, chunk in enumerate(document_chunks):

                self.chunks.append({
                    "source": file_path.name,
                    "chunk_id": index,
                    "content": chunk
                })

    def build_index(self):

        self.vectorizer = None
        self.document_vectors = None

        if not self.chunks:
            return

        texts = [
            item["content"]
            for item in self.chunks
        ]

        vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2)
        )

        try:
            vectors = vectorizer.fit_transform(texts)
        except ValueError:
            # Empty vocabulary, for example if all documents
            # contain only stop words.
            return

        self.vectorizer = vectorizer
        self.document_vectors = vectors

    def search(self, question, top_k=3):

        if self.vectorizer is None:
            return []

        query_vector = self.vectorizer.transform([question])

        scores = cosine_similarity(
            query_vector,
            self.document_vectors
        ).flatten()

        ranked_results = scores.argsort()[::-1]

        results = []

        for index in ranked_results:

            score = float(scores[index])

            if score <= 0:
                continue

            item = self.chunks[index]

            results.append({
                "source": item["source"],
                "chunk_id": item["chunk_id"],
                "score": round(score, 4),
                "content": item["content"]
            })

            if len(results) >= top_k:
                break

        return results