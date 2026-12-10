# ingestion/vision_captioner.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import base64
import uuid
import ollama
from memory.retriever import Retriever
import config

class VisionCaptioner:
    def __init__(self):
        self.retriever = Retriever()
        self.model     = config.VISION_MODEL

    def _encode_image(self, filepath: str) -> str:
        with open(filepath, 'rb') as f:
            return base64.b64encode(f.read()).decode('utf-8')

    def caption_photo(self, filepath: str, context: str = ""):
        try:
            fname  = os.path.basename(filepath)
            folder = os.path.basename(os.path.dirname(filepath))

            prompt = f"""Describe this photo in detail:
- Who is in this photo? (describe people by appearance)
- What are they doing?
- Where is this photo taken?
- What is the mood or occasion?
- Any text visible in the photo?
Folder context: {folder}
{context}"""

            response = ollama.chat(
                model=self.model,
                messages=[{
                    "role": "user",
                    "content": prompt,
                    "images": [filepath]
                }]
            )

            caption = response["message"]["content"]
            text    = f"Photo: {fname}\nFolder: {folder}\nDescription: {caption}"
            meta    = {
                "source"  : filepath,
                "type"    : "photo",
                "filename": fname,
                "folder"  : folder,
                "user_id" : "rahul"
            }
            self.retriever.add_to_memory(
                chunks   =[text],
                metadatas=[meta],
                ids      =[f"vision_{str(uuid.uuid4())}"]
            )
            print(f"✅ Captioned: {fname}")
            return caption

        except Exception as e:
            print(f"❌ Error: {filepath}: {e}")
            return ""

    def ingest_folder(self, folder: str = config.IMAGES_DIR):
        for root, dirs, files in os.walk(folder):
            for fname in files:
                if fname.lower().endswith(('.jpg','.jpeg','.png')):
                    self.caption_photo(os.path.join(root, fname))

    def ingest_people_folder(self):
        self.ingest_folder(config.PEOPLE_DIR)

if __name__ == "__main__":
    v = VisionCaptioner()
    v.ingest_folder()
    v.ingest_people_folder()