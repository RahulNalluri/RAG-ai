# ingest_all.py
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ingestion.doc_ingestor import DocIngestor
from ingestion.gmail_reader import GmailReader
from ingestion.drive_ingestor import DriveIngestor
from ingestion.contacts_ingestor import ContactsIngestor
from ingestion.whatsapp_chat_ingest import WhatsAppIngestor

print(" Starting full ingestion...\n")

print("📄 Documents...")
DocIngestor().ingest_folder()

print("\n📧 Gmail...")
GmailReader().fetch_and_store()

print("\n💾 Google Drive...")
DriveIngestor().sync()

print("\n👥 Contacts...")
ContactsIngestor().ingest()

# print("\n💬 WhatsApp...")
# WhatsAppIngestor().ingest_folder()

print("\n✅ All sources ingested!")