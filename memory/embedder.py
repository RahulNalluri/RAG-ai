from sentence_transformers import SentenceTransformer

class Embedder:
    def __init__(self):
        self.model = SentenceTransformer("all-MiniLM-L6-v2")

    def embed(self, texts: list) -> list:
        return self.model.encode(texts, show_progress_bar=False).tolist()

    def embed_single(self, text: str) -> list:
        return self.model.encode([text], show_progress_bar=False)[0].tolist()