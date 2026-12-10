# ingestion/face_identifier.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import face_recognition
import uuid
from memory.retriever import Retriever
import config

class FaceIdentifier:
    def __init__(self):
        self.retriever  = Retriever()
        self.known_faces, self.known_names = self._load_known_faces()

    def _load_known_faces(self):
        known_encodings = []
        known_names     = []
        people_dir      = config.PEOPLE_DIR

        for category in os.listdir(people_dir):
            cat_path = os.path.join(people_dir, category)
            if not os.path.isdir(cat_path):
                continue
            for fname in os.listdir(cat_path):
                if fname.lower().endswith(('.jpg','.jpeg','.png')):
                    fpath     = os.path.join(cat_path, fname)
                    name      = os.path.splitext(fname)[0]
                    img       = face_recognition.load_image_file(fpath)
                    encodings = face_recognition.face_encodings(img)
                    if encodings:
                        known_encodings.append(encodings[0])
                        known_names.append(f"{name} ({category})")
                        print(f"✅ Loaded reference: {name} [{category}]")
                    else:
                        print(f"⚠️ No face found in {fname} — skipping")

        return known_encodings, known_names

    def identify_photo(self, filepath: str):
        try:
            img       = face_recognition.load_image_file(filepath)
            locations = face_recognition.face_locations(img)
            encodings = face_recognition.face_encodings(img, locations)

            identified = []
            for encoding in encodings:
                matches = face_recognition.compare_faces(
                    self.known_faces, encoding, tolerance=0.5)
                name    = "Unknown"
                if True in matches:
                    name = self.known_names[matches.index(True)]
                identified.append(name)

            fname = os.path.basename(filepath)
            if identified:
                text = f"Photo: {fname}\nPeople identified: {', '.join(identified)}"
                meta = {
                    "source"  : filepath,
                    "type"    : "photo",
                    "people"  : ", ".join(identified),
                    "filename": fname,
                    "user_id" : "rahul"
                }
                self.retriever.add_to_memory(
                    chunks   =[text],
                    metadatas=[meta],
                    ids      =[f"photo_{str(uuid.uuid4())}"]
                )
                print(f"✅ {fname} → {', '.join(identified)}")
            else:
                print(f"⚠️ No faces found in {fname}")

        except Exception as e:
            print(f"❌ Error processing {filepath}: {e}")

    def ingest_folder(self, folder: str = config.IMAGES_DIR):
        for root, dirs, files in os.walk(folder):
            for fname in files:
                if fname.lower().endswith(('.jpg','.jpeg','.png')):
                    self.identify_photo(os.path.join(root, fname))

if __name__ == "__main__":
    f = FaceIdentifier()
    f.ingest_folder()