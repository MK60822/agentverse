from pathlib import Path
from typing import Any

from config import get_settings
from utils.logger import get_logger


class RAGTool:
    """Retrieves answers from local documents in data/ with optional ChromaDB storage."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.logger = get_logger(self.__class__.__name__)

    def ingest(self, collection_name: str = "bureaucracy_docs") -> dict[str, Any]:
        chunks = self._load_chunks()
        if not chunks:
            return {"collection": collection_name, "chunks": 0, "message": "No documents found in data/."}

        if not self.settings.openai_api_key:
            return {
                "collection": collection_name,
                "chunks": len(chunks),
                "message": "Documents loaded for lexical retrieval. Set OPENAI_API_KEY to persist embeddings in ChromaDB.",
            }

        try:
            import chromadb
            from chromadb.utils import embedding_functions

            embedding_fn = embedding_functions.OpenAIEmbeddingFunction(
                api_key=self.settings.openai_api_key,
                model_name=self.settings.embedding_model,
            )
            client = chromadb.PersistentClient(path=str(self.settings.vectorstore_dir))
            collection = client.get_or_create_collection(name=collection_name, embedding_function=embedding_fn)
            ids = [f"{chunk['source']}::{index}" for index, chunk in enumerate(chunks)]
            collection.upsert(
                ids=ids,
                documents=[chunk["text"] for chunk in chunks],
                metadatas=[{"source": chunk["source"]} for chunk in chunks],
            )
            return {"collection": collection_name, "chunks": len(chunks), "message": "Embeddings stored in ChromaDB."}
        except Exception as exc:
            self.logger.exception("ChromaDB ingest failed")
            return {
                "collection": collection_name,
                "chunks": len(chunks),
                "message": f"Fell back to lexical retrieval because ChromaDB ingest failed: {exc}",
            }

    def answer(self, question: str, collection_name: str = "bureaucracy_docs", top_k: int = 4) -> dict[str, Any]:
        self.logger.info("Running RAG query")
        chroma_answer = self._answer_from_chroma(question, collection_name, top_k)
        if chroma_answer:
            return chroma_answer

        chunks = self._rank_lexically(question, self._load_chunks(), top_k)
        if not chunks:
            return {
                "answer": "I do not have enough retrieved information to answer from local documents.",
                "chunks": [],
                "sources": [],
            }
        answer = "Based on the retrieved local documents:\n" + "\n".join(
            f"- {chunk['text'][:350].strip()}" for chunk in chunks
        )
        return {
            "answer": answer,
            "chunks": [chunk["text"] for chunk in chunks],
            "sources": sorted({chunk["source"] for chunk in chunks}),
        }

    def _answer_from_chroma(self, question: str, collection_name: str, top_k: int) -> dict[str, Any] | None:
        if not self.settings.openai_api_key:
            return None
        try:
            import chromadb
            from chromadb.utils import embedding_functions

            embedding_fn = embedding_functions.OpenAIEmbeddingFunction(
                api_key=self.settings.openai_api_key,
                model_name=self.settings.embedding_model,
            )
            client = chromadb.PersistentClient(path=str(self.settings.vectorstore_dir))
            collection = client.get_collection(name=collection_name, embedding_function=embedding_fn)
            result = collection.query(query_texts=[question], n_results=top_k)
            documents = result.get("documents", [[]])[0]
            metadatas = result.get("metadatas", [[]])[0]
            if not documents:
                return None
            return {
                "answer": "Based on retrieved documents:\n" + "\n".join(f"- {doc[:350].strip()}" for doc in documents),
                "chunks": documents,
                "sources": sorted({metadata.get("source", "unknown") for metadata in metadatas}),
            }
        except Exception:
            return None

    def _load_chunks(self) -> list[dict[str, str]]:
        chunks: list[dict[str, str]] = []
        for path in sorted(Path(self.settings.data_dir).glob("*")):
            if not path.is_file():
                continue
            text = self._read_document(path)
            for index, chunk in enumerate(self._split_text(text)):
                chunks.append({"source": f"{path.name}:{index + 1}", "text": chunk})
        return chunks

    def _read_document(self, path: Path) -> str:
        if path.suffix.lower() in {".txt", ".md", ".csv"}:
            return path.read_text(encoding="utf-8", errors="ignore")
        if path.suffix.lower() == ".pdf":
            try:
                from pypdf import PdfReader

                reader = PdfReader(str(path))
                return "\n".join(page.extract_text() or "" for page in reader.pages)
            except Exception as exc:
                self.logger.warning("Skipping unreadable PDF %s: %s", path.name, exc)
        return ""

    def _split_text(self, text: str, chunk_size: int = 900, overlap: int = 120) -> list[str]:
        clean = " ".join(text.split())
        if not clean:
            return []
        chunks = []
        start = 0
        while start < len(clean):
            chunks.append(clean[start : start + chunk_size])
            start += chunk_size - overlap
        return chunks

    def _rank_lexically(self, question: str, chunks: list[dict[str, str]], top_k: int) -> list[dict[str, str]]:
        terms = [term.lower() for term in question.split() if len(term) > 2]
        scored = []
        for chunk in chunks:
            text = chunk["text"].lower()
            # Exact phrase bonus + individual term score
            phrase_score = 2 if question.lower() in text else 0
            term_score = sum(text.count(term) for term in terms)
            total = phrase_score + term_score
            if total:
                scored.append((total, chunk))
        return [chunk for _, chunk in sorted(scored, key=lambda item: item[0], reverse=True)[:top_k]]
