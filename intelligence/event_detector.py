# intelligence/event_detector.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import uuid
from memory.chroma_store import ChromaStore
from memory.retriever import Retriever
from llm.ollama_client import OllamaClient
import config

class EventDetector:
    def __init__(self):
        self.store     = ChromaStore()
        self.retriever = Retriever()
        self.llm       = OllamaClient()

    def detect_events(self):
        results = self.store.collection.get(
            where={"type": "photo"}
        )
        if not results['ids']:
            print("⚠️ No photos found")
            return

        # group photos by folder
        folder_groups = {}
        for i, meta in enumerate(results['metadatas']):
            folder = meta.get('folder', 'unknown')
            if folder not in folder_groups:
                folder_groups[folder] = []
            folder_groups[folder].append({
                "doc" : results['documents'][i],
                "meta": meta,
                "id"  : results['ids'][i]
            })

        for folder, photos in folder_groups.items():
            if len(photos) < 2:
                continue

            sample = "\n".join([p['doc'][:200] for p in photos[:5]])
            prompt = f"""Based on these photo descriptions from folder '{folder}':
{sample}

In one sentence — what type of event or occasion do these photos represent?
Examples: college trip, birthday celebration, family gathering, casual hangout, festival"""

            event_type = self.llm.chat(prompt)

            text = f"Event detected in {folder}: {event_type}\nContains {len(photos)} photos."
            meta = {
                "source"    : "event_detector",
                "type"      : "event",
                "folder"    : folder,
                "event_type": event_type[:100],
                "photo_count": str(len(photos)),
                "user_id"   : "rahul"
            }
            self.retriever.add_to_memory(
                chunks   =[text],
                metadatas=[meta],
                ids      =[f"event_{folder}_{str(uuid.uuid4())}"]
            )
            print(f"✅ Event detected: {folder} → {event_type[:80]}")

if __name__ == "__main__":
    e = EventDetector()
    e.detect_events()