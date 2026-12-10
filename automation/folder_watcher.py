# automation/folder_watcher.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from ingestion.doc_ingestor import DocIngestor
from ingestion.vision_captioner import VisionCaptioner
from ingestion.contacts_ingestor import ContactsIngestor
import config

class FileHandler(FileSystemEventHandler):
    def __init__(self):
        self.doc_ingestor     = DocIngestor()
        self.vision_captioner = VisionCaptioner()

    def _handle_file(self, filepath: str):
        ext  = os.path.splitext(filepath)[1].lower()
        name = os.path.basename(filepath)

        # contacts.json
        if name == 'contacts.json':
            print(f"👥 contacts.json changed — re-ingesting...")
            from memory.chroma_store import ChromaStore
            db      = ChromaStore()
            results = db.collection.get(where={'type': 'contact'})
            if results['ids']:
                db.collection.delete(ids=results['ids'])
            ContactsIngestor().ingest()
            print(f"✅ Contacts updated!")
            return

        # documents
        if ext in ['.pdf', '.txt', '.md', '.csv']:
            print(f"📄 Ingesting: {name}")
            self.doc_ingestor.ingest_file(filepath)
            print(f"✅ Done: {name}")

        # images
        elif ext in ['.jpg', '.jpeg', '.png', '.webp']:
            print(f"🖼️ Captioning: {name}")
            self.vision_captioner.caption_photo(filepath)
            print(f"✅ Done: {name}")

    def on_created(self, event):
        if event.is_directory:
            return
        self._handle_file(event.src_path)

    def on_modified(self, event):
        if event.is_directory:
            return
        # only handle contacts.json on modify
        if os.path.basename(event.src_path) == 'contacts.json':
            self._handle_file(event.src_path)

def start_watcher():
    folders = [
        config.DOCUMENTS_DIR,
        config.IMAGES_DIR,
        config.PEOPLE_DIR,
        config.SCREENSHOTS_DIR,
        config.DATA_DIR,
    ]

    handler  = FileHandler()
    observer = Observer()

    for folder in folders:
        if os.path.exists(folder):
            observer.schedule(handler, folder, recursive=True)
            print(f"👀 Watching: {folder}")

    observer.start()
    print("\n🚀 Folder watcher running!")
    print("Edit contacts.json → auto re-ingests")
    print("Drop any file → auto ingests")
    print("Press Ctrl+C to stop\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()

if __name__ == "__main__":
    start_watcher()