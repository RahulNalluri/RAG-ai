# memory/chroma_store.py
import chromadb
from chromadb.config import Settings
import config

class ChromaStore:
    def __init__(self):
        self.client = chromadb.PersistentClient(
            path=config.CHROMA_DIR
        )
        self.collection = self.client.get_or_create_collection(
            name=config.CHROMA_COLLECTION,
            metadata={"hnsw:space": "cosine"}
        )

    def add(self, documents: list, embeddings: list, metadatas: list, ids: list):
        self.collection.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )

    def query(self, embedding: list, n_results: int = 5):
        return self.collection.query(
            query_embeddings=[embedding],
            n_results=n_results
        )

    def count(self):
        return self.collection.count()