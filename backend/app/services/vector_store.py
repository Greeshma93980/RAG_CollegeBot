import json
from pathlib import Path

from chromadb import PersistentClient
from sentence_transformers import SentenceTransformer

from app.core.config import get_settings

settings = get_settings()


class VectorStore:
    def __init__(self):
        self.client = PersistentClient(path=settings.chroma_persist_directory)
        self.collection = self.client.get_or_create_collection(
            name=settings.chroma_collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        self.embedding_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

    def embed_text(self, text: str):
        return self.embedding_model.encode(text).tolist()

    def upsert_chunks(self, document_id: str, filename: str, category: str, department: str, chunks: list[dict]):
        ids = []
        metadatas = []
        documents = []
        embeddings = []
        for idx, chunk in enumerate(chunks):
            chunk_id = f"{document_id}-{idx}"
            ids.append(chunk_id)
            doc_text = chunk["content"]
            documents.append(doc_text)
            embeddings.append(self.embed_text(doc_text))
            metadata = {
                "document_id": document_id,
                "document_name": filename,
                "category": category,
                "department": department,
                "page_number": chunk.get("page_number"),
                "chunk_index": idx,
                "source": f"{filename} page {chunk.get('page_number') or 'n/a'}",
            }
            metadatas.append(metadata)
        if ids:
            self.collection.upsert(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
            )
        return ids

    def query(self, query_text: str, top_k: int = 4):
        result = self.collection.query(
            query_embeddings=[self.embed_text(query_text)],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        items = []
        for idx, doc in enumerate(result.get("documents", [[]])[0]):
            distance = result.get("distances", [[]])[0][idx]
            similarity = max(0.0, 1.0 - float(distance))
            items.append({
                "content": doc,
                "metadata": result.get("metadatas", [[]])[0][idx],
                "similarity_score": similarity,
                "distance": distance,
            })
        return items

    def delete_document(self, document_id: str):
        ids = self.collection.get(where={"document_id": document_id}, include=["ids"]).get("ids", [])
        if ids:
            self.collection.delete(ids=ids)

    def reset_document(self, document_id: str):
        self.delete_document(document_id)


vector_store = VectorStore()
