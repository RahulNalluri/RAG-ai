# intelligence/task_extractor.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import uuid
from memory.chroma_store import ChromaStore
from memory.retriever import Retriever
from llm.ollama_client import OllamaClient
import config

class TaskExtractor:
    def __init__(self):
        self.store     = ChromaStore()
        self.retriever = Retriever()
        self.llm       = OllamaClient()

    def extract_from_emails(self):
        results = self.store.collection.get(
            where={"type": "email"}
        )
        if not results['ids']:
            print("⚠️ No emails found")
            return

        print(f"🔍 Scanning {len(results['ids'])} emails for tasks...")
        for i, doc in enumerate(results['documents']):
            prompt = f"""Read this email and extract any tasks, deadlines, or action items.
Return ONLY if there is a clear task/deadline. Otherwise return "NONE".
Format: TASK: <task description> | DEADLINE: <date or 'not specified'>

Email:
{doc[:500]}"""

            response = self.llm.chat(prompt)
            if "NONE" not in response and "TASK:" in response:
                meta = {
                    "source"  : "task_extractor",
                    "type"    : "task",
                    "origin"  : "email",
                    "status"  : "pending",
                    "user_id" : "rahul"
                }
                self.retriever.add_to_memory(
                    chunks   =[response],
                    metadatas=[meta],
                    ids      =[f"task_email_{str(uuid.uuid4())}"]
                )
                print(f"✅ Task found: {response[:80]}")

    def extract_from_whatsapp(self):
        results = self.store.collection.get(
            where={"type": "whatsapp"}
        )
        if not results['ids']:
            print("⚠️ No WhatsApp messages found")
            return

        print(f"🔍 Scanning {len(results['ids'])} WhatsApp chunks for tasks...")
        for i, doc in enumerate(results['documents'][:50]):
            prompt = f"""Read this WhatsApp conversation and extract any commitments, reminders or tasks.
Return ONLY if there is a clear commitment. Otherwise return "NONE".
Format: TASK: <task description> | DEADLINE: <date or 'not specified'>

Chat:
{doc[:500]}"""

            response = self.llm.chat(prompt)
            if "NONE" not in response and "TASK:" in response:
                meta = {
                    "source"  : "task_extractor",
                    "type"    : "task",
                    "origin"  : "whatsapp",
                    "status"  : "pending",
                    "user_id" : "rahul"
                }
                self.retriever.add_to_memory(
                    chunks   =[response],
                    metadatas=[meta],
                    ids      =[f"task_wa_{str(uuid.uuid4())}"]
                )
                print(f"✅ Task found: {response[:80]}")

    def extract_all(self):
        self.extract_from_emails()
        print("\n✅ Task extraction complete!")

if __name__ == "__main__":
    t = TaskExtractor()
    t.extract_all()