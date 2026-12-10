# ingestion/doc_ingestor.py
import os
import uuid
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from memory.retriever import Retriever
import config

class DocIngestor:
    def __init__(self):
        self.retriever = Retriever()
        self.splitter  = RecursiveCharacterTextSplitter(
            chunk_size    = config.CHUNK_SIZE,
            chunk_overlap = config.CHUNK_OVERLAP
        )

    def ingest_file(self, filepath: str, drive_file_id: str = "", owner: str = "rahul"):
        ext  = os.path.splitext(filepath)[1].lower()
        docs = []

        if ext == ".pdf":
            loader = PyPDFLoader(filepath)
            docs   = loader.load()
        elif ext in [".txt", ".md", ".csv"]:
            loader = TextLoader(filepath, encoding="utf-8")
            docs   = loader.load()
        else:
            print(f"⚠️ Unsupported file: {filepath}")
            return

        chunks = self.splitter.split_documents(docs)
        texts  = [c.page_content for c in chunks if c.page_content.strip()]

        if not texts:
            print(f"⚠️ No text found in {os.path.basename(filepath)} — skipping")
            return

        metas = [{
            "source"        : os.path.basename(filepath),
            "filepath"      : filepath,
            "drive_file_id" : drive_file_id,
            "type"          : "document",
            "owner"         : owner,
            "user_id"       : "rahul"
        } for _ in texts]

        ids = [str(uuid.uuid4()) for _ in texts]
        self.retriever.add_to_memory(texts, metas, ids)
        print(f"✅ Ingested {len(texts)} chunks from {os.path.basename(filepath)} [{owner}]")

    def ingest_folder(self, folder: str = config.DOCUMENTS_DIR):
        for fname in os.listdir(folder):
            fpath = os.path.join(folder, fname)
            if os.path.isfile(fpath):
                self.ingest_file(fpath)

if __name__ == "__main__":
    d = DocIngestor()
    d.ingest_folder()