"""
Document Processing Service — ChromaDB v1.5.x compatible
Pipeline: Document → Extract Text → Chunk → ChromaDB (semantic) + SQLite (structured)
Uses local sentence-transformers embeddings — no API required
"""

import os
from typing import List, Dict, Any, Optional
try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None
try:
    from docx import Document as DocxDocument
except ImportError:
    DocxDocument = None
try:
    import chromadb
except ImportError:
    chromadb = None
from backend.config import settings


class DocumentProcessor:
    """
    Processes uploaded documents and stores them in:
    - ChromaDB  → semantic vector search
    - SQLite    → structured metadata (handled by SQLAlchemy models)

    Flow:
        DOCUMENTS
            ↓
        DocumentProcessor
            ↓
        ┌──────────────┬────────────────┐
        │   SQLite     │   ChromaDB     │
        │  structured  │  semantic      │
        │    data      │  retrieval     │
        └──────┬───────┴────────┬───────┘
               └───────┬────────┘
                       ↓
               DocumentAgent / ReActAgent
                       ↓
               EvidenceRecords
    """

    def __init__(self):
        self._chroma_client = None
        self._collection = None
        self._embedding_fn = None

    def _get_client(self):
        """Lazy-initialize ChromaDB client (v1.5.x API)."""
        if self._chroma_client is None:
            if chromadb is None:
                raise RuntimeError("ChromaDB is not installed; semantic retrieval is unavailable")
            os.makedirs("./chroma_db", exist_ok=True)
            self._chroma_client = chromadb.PersistentClient(path="./chroma_db")
        return self._chroma_client

    def _get_embedding_function(self):
        """Lazy-load sentence-transformers embedding function."""
        if self._embedding_fn is None:
            try:
                from chromadb.utils.embedding_functions import (
                    SentenceTransformerEmbeddingFunction,
                )
                self._embedding_fn = SentenceTransformerEmbeddingFunction(
                    model_name="all-MiniLM-L6-v2"
                )
                print("Embeddings: sentence-transformers (all-MiniLM-L6-v2)")
            except Exception as e:
                print(f"sentence-transformers unavailable ({e}), using ChromaDB default")
                self._embedding_fn = None  # ChromaDB uses its own ONNX fallback
        return self._embedding_fn

    def _get_collection(self):
        """Get or create the ChromaDB collection."""
        if self._collection is None:
            client = self._get_client()
            ef = self._get_embedding_function()
            kwargs = {
                "name": "project_documents",
                "metadata": {"description": "CarbonGuard project supporting documents"},
            }
            if ef is not None:
                kwargs["embedding_function"] = ef
            self._collection = client.get_or_create_collection(**kwargs)
        return self._collection

    # ── Text Extraction ──────────────────────────────────────────────────────

    def extract_text_from_pdf(self, file_path: str) -> str:
        try:
            if PdfReader is None:
                raise RuntimeError("PDF extraction requires pypdf")
            reader = PdfReader(file_path)
            return "\n".join(
                page.extract_text() or "" for page in reader.pages
            ).strip()
        except Exception as e:
            print(f"PDF extraction error ({file_path}): {e}")
            return ""

    def extract_text_from_docx(self, file_path: str) -> str:
        try:
            if DocxDocument is None:
                raise RuntimeError("DOCX extraction requires python-docx")
            doc = DocxDocument(file_path)
            return "\n".join(p.text for p in doc.paragraphs).strip()
        except Exception as e:
            print(f"DOCX extraction error ({file_path}): {e}")
            return ""

    def extract_text(self, file_path: str) -> str:
        ext = os.path.splitext(file_path)[1].lower()
        if ext == ".pdf":
            return self.extract_text_from_pdf(file_path)
        elif ext in (".docx", ".doc"):
            return self.extract_text_from_docx(file_path)
        return ""

    # ── Chunking ─────────────────────────────────────────────────────────────

    def chunk_text(
        self, text: str, chunk_size: int = 800, overlap: int = 150
    ) -> List[str]:
        """Split text into overlapping chunks at sentence boundaries."""
        chunks, start = [], 0
        length = len(text)
        while start < length:
            end = min(start + chunk_size, length)
            chunk = text[start:end]
            # Break at sentence boundary if not at end
            if end < length:
                bp = max(chunk.rfind("."), chunk.rfind("\n"))
                if bp > chunk_size // 2:
                    chunk = chunk[: bp + 1]
                    end = start + bp + 1
            stripped = chunk.strip()
            if stripped:
                chunks.append(stripped)
            start = end - overlap if end < length else end
        return chunks

    # ── ChromaDB Storage ─────────────────────────────────────────────────────

    def process_and_store_document(
        self,
        doc_id: int,
        project_id: int,
        file_path: str,
        doc_type: str,
    ) -> Dict[str, Any]:
        """Extract, chunk, and store a document in ChromaDB."""
        text = self.extract_text(file_path)
        if not text:
            return {"doc_id": doc_id, "status": "failed", "reason": "No text extracted"}

        chunks = self.chunk_text(text)
        if not chunks:
            return {"doc_id": doc_id, "status": "failed", "reason": "No chunks produced"}

        try:
            collection = self._get_collection()

            # Remove existing chunks for this doc (re-processing)
            try:
                existing = collection.get(
                    where={"doc_id": str(doc_id)},
                    include=[],
                )
                if existing["ids"]:
                    collection.delete(ids=existing["ids"])
            except Exception:
                pass

            ids = [f"doc_{doc_id}_chunk_{i}" for i in range(len(chunks))]
            metadatas = [
                {
                    "doc_id": str(doc_id),
                    "project_id": str(project_id),
                    "doc_type": doc_type,
                    "chunk_index": str(i),
                    "file_path": file_path,
                    "filename": os.path.basename(file_path),
                }
                for i in range(len(chunks))
            ]

            collection.add(documents=chunks, ids=ids, metadatas=metadatas)

            return {
                "doc_id": doc_id,
                "status": "success",
                "chunks_stored": len(chunks),
                "text_length": len(text),
            }
        except Exception as e:
            return {"doc_id": doc_id, "status": "failed", "reason": str(e)}

    # ── Semantic Search ───────────────────────────────────────────────────────

    def query_project_documents(
        self,
        project_id: int,
        query: str,
        n_results: int = 5,
    ) -> Dict[str, Any]:
        """Semantic search across all documents for a project."""
        try:
            collection = self._get_collection()

            # Count docs for this project first
            count_result = collection.get(
                where={"project_id": str(project_id)}, include=[]
            )
            total = len(count_result["ids"])
            if total == 0:
                return {"documents": [], "metadatas": [], "distances": [],
                        "message": "No documents indexed for this project"}

            actual_n = min(n_results, total)
            results = collection.query(
                query_texts=[query],
                n_results=actual_n,
                where={"project_id": str(project_id)},
            )
            return {
                "documents": results["documents"][0] if results["documents"] else [],
                "metadatas": results["metadatas"][0] if results["metadatas"] else [],
                "distances": results["distances"][0] if results["distances"] else [],
            }
        except Exception as e:
            return {"documents": [], "metadatas": [], "distances": [],
                    "error": str(e)}

    def query_knowledge_base(
        self, query: str, n_results: int = 5, collection_name: str = "ccn_knowledge"
    ) -> Dict[str, Any]:
        """Query the CCN scientific knowledge base."""
        try:
            client = self._get_client()
            ef = self._get_embedding_function()
            kwargs = {"name": collection_name}
            if ef:
                kwargs["embedding_function"] = ef
            try:
                col = client.get_collection(**kwargs)
            except Exception:
                return {"documents": [], "message": f"Knowledge base '{collection_name}' not loaded yet"}

            results = col.query(query_texts=[query], n_results=n_results)
            return {
                "documents": results["documents"][0] if results["documents"] else [],
                "metadatas": results["metadatas"][0] if results["metadatas"] else [],
            }
        except Exception as e:
            return {"documents": [], "error": str(e)}

    def get_collection_stats(self) -> Dict[str, Any]:
        """Return stats about the ChromaDB collection."""
        try:
            col = self._get_collection()
            count = col.count()
            return {"status": "ok", "total_chunks": count}
        except Exception as e:
            return {"status": "error", "error": str(e)}
