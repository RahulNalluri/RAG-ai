# memory/conversation_memory.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import uuid
from datetime import datetime
from memory.chroma_store import ChromaStore
from memory.retriever import Retriever

class ConversationMemory:
    def __init__(self, user_id: str = "rahul"):
        self.store   = ChromaStore()
        self.retriever = Retriever()
        self.user_id = user_id
        self.session  = str(uuid.uuid4())[:8]

    def save_turn(self, question: str, answer: str):
        text = f"User asked: {question}\nAssistant answered: {answer}"
        meta = {
            "type"      : "conversation",
            "session"   : self.session,
            "timestamp" : datetime.now().isoformat(),
            "user_id"   : self.user_id
        }
        self.retriever.add_to_memory(
            chunks   =[text],
            metadatas=[meta],
            ids      =[f"conv_{self.session}_{str(uuid.uuid4())[:8]}"]
        )

    def get_recent(self, n: int = 5) -> str:
        results = self.store.collection.get(
            where={"$and": [
                {"type"   : {"$eq": "conversation"}},
                {"user_id": {"$eq": self.user_id}}
            ]}
        )
        if not results['documents']:
            return ""

        # sort by timestamp
        combined = list(zip(
            results['documents'],
            results['metadatas']
        ))
        combined.sort(
            key=lambda x: x[1].get('timestamp', ''),
            reverse=True
        )
        recent = combined[:n]
        return "\n".join([doc for doc, _ in recent])