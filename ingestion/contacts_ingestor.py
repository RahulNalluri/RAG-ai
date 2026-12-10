# ingestion/contacts_ingestor.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import uuid
from datetime import datetime
from memory.retriever import Retriever
import config

class ContactsIngestor:
    def __init__(self):
        self.retriever = Retriever()

    def _days_until_birthday(self, birthday: str) -> str:
        if not birthday:
            return ""
        try:
            bday  = datetime.strptime(birthday, "%Y-%m-%d")
            today = datetime.now()
            bday_this_year = bday.replace(year=today.year)
            days  = (bday_this_year - today).days
            if days < 0:
                bday_this_year = bday.replace(year=today.year + 1)
                days = (bday_this_year - today).days
            return f"{days} days until birthday"
        except:
            return ""

    def ingest(self):
        with open(config.CONTACTS_FILE, 'r') as f:
            data = json.load(f)

        for contact in data['contacts']:
            name     = contact['name']
            rel      = contact['relationship']
            birthday = contact.get('birthday', '')
            phone    = contact.get('phone', '')
            notes    = contact.get('notes', '')
            days_str = self._days_until_birthday(birthday)

            # context-aware rich text — all info in one chunk
            text = f"""{name} is Rahul's {rel}.
Name: {name}
Relationship: {rel}
Birthday: {birthday} ({days_str})
Phone: {phone}
Notes: {notes}
Also referred to as: {notes.replace('also known as', '').strip() if 'also known as' in notes.lower() else name.split()[0]}"""

            meta = {
                "source"      : "contacts",
                "type"        : "contact",
                "name"        : name,
                "relationship": rel,
                "birthday"    : birthday,
                "phone"       : phone,
                "user_id"     : "rahul"
            }
            self.retriever.add_to_memory(
                chunks   =[text],
                metadatas=[meta],
                ids      =[f"contact_{name.lower().replace(' ','_')}"]
            )
            print(f"✅ Stored: {name} [{rel}]")

if __name__ == "__main__":
    c = ContactsIngestor()
    c.ingest()