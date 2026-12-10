# ingestion/relationship_tagger.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import uuid
from memory.retriever import Retriever
from memory.chroma_store import ChromaStore
import config

class RelationshipTagger:
    def __init__(self):
        self.retriever = Retriever()
        self.store     = ChromaStore()
        self.contacts  = self._load_contacts()

    def _load_contacts(self):
        with open(config.CONTACTS_FILE, 'r') as f:
            data = json.load(f)
        return {c['name'].lower(): c for c in data['contacts']}

    def _get_relationship(self, name: str) -> str:
        folder_map = {
            'family'      : 'family',
            'collegemates': 'friend',
            'collagemates': 'friend',
            'schoolmates' : 'friend'
        }
        name_lower = name.lower().split('(')[0].strip()

        if name_lower in folder_map:
            return folder_map[name_lower]

        for contact_name, contact in self.contacts.items():
            if name_lower in contact_name or contact_name in name_lower:
                return contact['relationship']
        return "unknown"

    def tag_photo_memories(self):
        results = self.store.collection.get(
            where={"type": "photo"}
        )
        if not results['ids']:
            print("⚠️ No photos found in ChromaDB")
            return

        tagged = 0
        for i, doc in enumerate(results['documents']):
            meta   = results['metadatas'][i]
            folder = meta.get('folder', '')
            people = meta.get('people', '')

            # use folder as relationship context
            relationship = self._get_relationship(folder)

            enhanced_text = doc + f"\nFolder: {folder}\nRelationship context: {relationship}"
            new_meta = {
                **meta,
                "relationship": relationship
            }

            self.store.collection.update(
                ids      =[results['ids'][i]],
                documents=[enhanced_text],
                metadatas=[new_meta]
            )
            tagged += 1

        print(f"✅ Tagged {tagged} photos with relationships")

if __name__ == "__main__":
    r = RelationshipTagger()
    r.tag_photo_memories()