# ingestion/whatsapp_chat_ingest.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import re
import uuid
import time
from deep_translator import GoogleTranslator
from memory.retriever import Retriever
import config

class WhatsAppIngestor:
    def __init__(self):
        self.retriever  = Retriever()
        self.translator = GoogleTranslator(source='auto', target='en')

    def _translate(self, text: str) -> str:
        try:
            time.sleep(0.1)
            return self.translator.translate(text[:4999])
        except:
            return text

    def _parse_chat(self, filepath: str):
        messages = []
        pattern  = r'(\d{1,2}/\d{1,2}/\d{2,4}),\s(\d{1,2}:\d{2})\s-\s([^:]+):\s(.+)'

        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                match = re.match(pattern, line.strip())
                if match:
                    date, time_str, sender, message = match.groups()
                    if '<Media omitted>' in message:
                        continue
                    messages.append({
                        "date"   : date.strip(),
                        "time"   : time_str.strip(),
                        "sender" : sender.strip(),
                        "message": message.strip()
                    })
        return messages

    def _chunk_messages(self, messages: list, chunk_size: int = 20):
        chunks = []
        for i in range(0, len(messages), chunk_size):
            batch = messages[i:i+chunk_size]
            text  = "\n".join([
                f"[{m['date']} {m['time']}] {m['sender']}: {m['message']}"
                for m in batch
            ])
            print(f"  Translating chunk {i//chunk_size + 1}...")
            translated = self._translate(text)
            chunks.append({
                "text"  : translated,
                "start" : batch[0]['date'],
                "end"   : batch[-1]['date'],
                "people": list(set([m['sender'] for m in batch]))
            })
        return chunks

    def ingest_file(self, filepath: str):
        fname    = os.path.basename(filepath)
        messages = self._parse_chat(filepath)

        if not messages:
            print(f"⚠️ No messages parsed from {fname}")
            return

        print(f"📱 Parsing {len(messages)} messages from {fname}")
        chunks = self._chunk_messages(messages)

        for chunk in chunks:
            meta = {
                "source"  : fname,
                "type"    : "whatsapp",
                "start"   : chunk['start'],
                "end"     : chunk['end'],
                "people"  : ", ".join(chunk['people']),
                "user_id" : "rahul"
            }
            self.retriever.add_to_memory(
                chunks   =[chunk['text']],
                metadatas=[meta],
                ids      =[str(uuid.uuid4())]
            )
        print(f"✅ Ingested {len(chunks)} chunks from {fname}")

    def ingest_folder(self):
        folder = config.WHATSAPP_DIR
        files  = [f for f in os.listdir(folder) if f.endswith('.txt')]
        if not files:
            print("⚠️ No .txt files found in whatsapp_exports/")
            return
        for fname in files:
            self.ingest_file(os.path.join(folder, fname))

if __name__ == "__main__":
    w = WhatsAppIngestor()
    w.ingest_folder()