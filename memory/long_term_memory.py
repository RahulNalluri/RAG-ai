# memory/long_term_memory.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import uuid
from datetime import datetime
from memory.retriever import Retriever
from llm.ollama_client import OllamaClient

class LongTermMemory:
    def __init__(self, user_id: str = "rahul"):
        self.retriever = Retriever()
        self.llm       = OllamaClient()
        self.user_id   = user_id

    def extract_and_store(self, conversation: str):
        prompt = f"""Read this conversation and extract important facts about Rahul.
Only extract clear facts like preferences, habits, goals, relationships.
Return ONLY if clear facts found. Format: FACT: <fact>
Otherwise return NONE.

Conversation:
{conversation[:500]}"""

        response = self.llm.chat(prompt)
        if "NONE" not in response and "FACT:" in response:
            meta = {
                "type"     : "long_term_memory",
                "timestamp": datetime.now().isoformat(),
                "user_id"  : self.user_id
            }
            self.retriever.add_to_memory(
                chunks   =[response],
                metadatas=[meta],
                ids      =[f"ltm_{str(uuid.uuid4())}"]
            )
            print(f"🧠 Learned: {response[:80]}")

    def get_facts(self) -> str:
        from memory.chroma_store import ChromaStore
        store   = ChromaStore()
        results = store.collection.get(
            where={"type": {"$eq": "long_term_memory"}}
        )
        if not results['documents']:
            return ""
        return "\n".join(results['documents'])