# intelligence/reminder_engine.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import uuid
import asyncio
from datetime import datetime
from telegram import Bot
from memory.chroma_store import ChromaStore
from memory.retriever import Retriever
import config

class ReminderEngine:
    def __init__(self):
        self.store     = ChromaStore()
        self.retriever = Retriever()
        self.bot       = Bot(token=config.TELEGRAM_BOT_TOKEN)

    async def send_telegram(self, message: str):
        await self.bot.send_message(
            chat_id = config.TELEGRAM_CHAT_ID,
            text    = message
        )
        print(f"✅ Telegram sent: {message[:50]}")

    def add_reminder(self, text: str, remind_at: str):
        meta = {
            "source"    : "reminder_engine",
            "type"      : "reminder",
            "text"      : text,
            "remind_at" : remind_at,
            "status"    : "pending",
            "user_id"   : "rahul"
        }
        self.retriever.add_to_memory(
            chunks   =[f"Reminder: {text} at {remind_at}"],
            metadatas=[meta],
            ids      =[f"reminder_{str(uuid.uuid4())}"]
        )
        print(f"✅ Reminder saved: {text} at {remind_at}")

    async def check_and_fire(self):
        results = self.store.collection.get(
            where={"$and": [
            {"type": {"$eq": "reminder"}},
            {"status": {"$eq": "pending"}}
    ]}
        )
        if not results['ids']:
            return

        now = datetime.now().strftime("%H:%M")
        today = datetime.now().strftime("%Y-%m-%d")

        for i, meta in enumerate(results['metadatas']):
            remind_at = meta.get('remind_at', '')
            text      = meta.get('text', '')

            if now in remind_at or today in remind_at:
                await self.send_telegram(f"⏰ Reminder: {text}")
                # mark as done
                self.store.collection.update(
                    ids      =[results['ids'][i]],
                    metadatas=[{**meta, "status": "done"}]
                )

    def run_check(self):
        asyncio.run(self.check_and_fire())

if __name__ == "__main__":
    r = ReminderEngine()
    # Test — add a reminder
    r.add_reminder("Test reminder from RAG-ai", datetime.now().strftime("%H:%M"))
    r.run_check()