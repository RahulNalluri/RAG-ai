# ingestion/screenshot_ingestor.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import uuid
import pytesseract
import ollama
from PIL import Image
from memory.retriever import Retriever
import config

# set tesseract path for Windows
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

class ScreenshotIngestor:
    def __init__(self):
        self.retriever = Retriever()
        self.model     = config.VISION_MODEL

    def _ocr_text(self, filepath: str) -> str:
        try:
            img  = Image.open(filepath)
            text = pytesseract.image_to_string(img)
            return text.strip()
        except:
            return ""

    def _llava_caption(self, filepath: str, note: str = "") -> str:
        try:
            prompt = f"""Describe this screenshot:
- What text is visible?
- What website or app is shown?
- What is the main content?
- Any important information?
User note: {note}"""
            response = ollama.chat(
                model    = self.model,
                messages = [{
                    "role"   : "user",
                    "content": prompt,
                    "images" : [filepath]
                }]
            )
            return response["message"]["content"]
        except:
            return ""

    def caption_and_store(self, filepath: str, user_note: str = ""):
        try:
            fname      = os.path.basename(filepath)
            ocr_text   = self._ocr_text(filepath)
            llava_desc = self._llava_caption(filepath, user_note)

            text = f"""Screenshot: {fname}
User note: {user_note}
OCR text: {ocr_text}
Description: {llava_desc}"""

            meta = {
                "source"  : filepath,
                "filename": fname,
                "type"    : "screenshot",
                "note"    : user_note,
                "user_id" : "rahul"
            }
            self.retriever.add_to_memory(
                chunks   =[text],
                metadatas=[meta],
                ids      =[f"screenshot_{str(uuid.uuid4())}"]
            )
            print(f"✅ Screenshot stored: {fname}")
            return llava_desc
        except Exception as e:
            print(f"❌ Error: {e}")
            return ""

    def ingest_folder(self):
        folder = config.SCREENSHOTS_DIR
        for fname in os.listdir(folder):
            if fname.lower().endswith(('.jpg','.jpeg','.png')):
                fpath = os.path.join(folder, fname)
                self.caption_and_store(fpath)
        print("✅ All screenshots ingested!")

if __name__ == "__main__":
    s = ScreenshotIngestor()
    s.ingest_folder()