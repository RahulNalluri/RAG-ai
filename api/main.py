# api/main.py
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import shutil
import uuid

from memory.retriever import Retriever
from memory.chroma_store import ChromaStore
from llm.ollama_client import OllamaClient
from memory.conversation_memory import ConversationMemory
from memory.long_term_memory import LongTermMemory
from intelligence.habit_tracker import HabitTracker
from intelligence.reminder_engine import ReminderEngine
import config

app = FastAPI(title="RAG-ai API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

retriever   = Retriever()
llm         = OllamaClient()
conv_memory = ConversationMemory()
ltm         = LongTermMemory()
db          = ChromaStore()

# ── Models ──────────────────────────────────────
class ChatRequest(BaseModel):
    message: str

class ReminderRequest(BaseModel):
    text: str
    time: str

class HabitRequest(BaseModel):
    name: str
    remind_times: list

class HabitDoneRequest(BaseModel):
    name: str

class ContactRequest(BaseModel):
    name: str
    relationship: str
    birthday: str = ""
    phone: str = ""
    notes: str = ""

# ── Chat ────────────────────────────────────────
@app.post("/chat")
async def chat(req: ChatRequest):
    query       = req.message
    recent_conv = conv_memory.get_recent(3)
    facts       = ltm.get_facts()

    # contact query
    contact_kw = ['friend','family','birthday','phone','who is',
                  'who are','mother','father','sister','brother']
    is_contact = any(kw in query.lower() for kw in contact_kw)

    if is_contact:
        contact_results = db.collection.get(
            where={"type": {"$eq": "contact"}})
        context_text = "\n\n".join(
            contact_results['documents']) if contact_results['documents'] else ""
        citations = ["[contacts]"]
    else:
        results      = retriever.search(query, n_results=20)
        context_text = "\n".join([r['text'] for r in results])
        citations    = [r.get('citation','') for r in results]

    full_context = ""
    if facts:
        full_context += f"Facts:\n{facts}\n\n"
    if recent_conv:
        full_context += f"Recent:\n{recent_conv}\n\n"
    full_context += f"Data:\n{context_text}"

    answer = llm.chat(query, full_context, citations=citations)
    conv_memory.save_turn(query, answer)
    ltm.extract_and_store(f"Q:{query}\nA:{answer}")

    return {"answer": answer, "citations": citations}

# ── Documents ───────────────────────────────────
@app.get("/documents")
async def get_documents():
    results = db.collection.get(where={"type": {"$eq": "document"}})
    seen    = {}
    for meta in results['metadatas']:
        source = meta.get('source','')
        if source not in seen:
            seen[source] = {
                "name" : source,
                "owner": meta.get('owner','rahul'),
                "type" : "document"
            }
    return {"documents": list(seen.values())}

@app.post("/upload/document")
async def upload_document(
    file : UploadFile = File(...),
    owner: str        = Form("rahul")
):
    fname = file.filename
    fpath = os.path.join(config.DOCUMENTS_DIR, fname)
    with open(fpath, "wb") as f:
        shutil.copyfileobj(file.file, f)

    from ingestion.doc_ingestor import DocIngestor
    DocIngestor().ingest_file(fpath, owner=owner)
    return {"message": f"✅ {fname} uploaded and ingested!"}

@app.post("/upload/screenshot")
async def upload_screenshot(
    file: UploadFile = File(...),
    note: str        = Form("")
):
    fname = f"screenshot_{uuid.uuid4()}.jpg"
    fpath = os.path.join(config.SCREENSHOTS_DIR, fname)
    with open(fpath, "wb") as f:
        shutil.copyfileobj(file.file, f)

    from ingestion.screenshot_ingestor import ScreenshotIngestor
    ScreenshotIngestor().caption_and_store(fpath, user_note=note)
    return {"message": "✅ Screenshot saved and processed!"}

@app.post("/upload/photo")
async def upload_photo(
    file    : UploadFile = File(...),
    category: str        = Form("images")
):
    fname  = file.filename
    folder = os.path.join(config.IMAGES_DIR, category)
    os.makedirs(folder, exist_ok=True)
    fpath  = os.path.join(folder, fname)
    with open(fpath, "wb") as f:
        shutil.copyfileobj(file.file, f)

    from ingestion.vision_captioner import VisionCaptioner
    VisionCaptioner().caption_photo(fpath)
    return {"message": f"✅ Photo saved and captioned!"}

# ── Photos ──────────────────────────────────────
@app.get("/photos")
async def get_photos():
    results = db.collection.get(where={"type": {"$eq": "photo"}})
    photos  = []
    seen    = set()
    for meta in results['metadatas']:
        src = meta.get('source','')
        if src not in seen and os.path.exists(src):
            seen.add(src)
            photos.append({
                "path"    : src,
                "filename": meta.get('filename', os.path.basename(src)),
                "folder"  : meta.get('folder',''),
            })
    return {"photos": photos[:50]}

@app.get("/photo/{filename}")
async def get_photo(filename: str):
    from fastapi.responses import FileResponse
    results = db.collection.get(where={"type": {"$eq": "photo"}})
    for meta in results['metadatas']:
        if meta.get('filename') == filename:
            fpath = meta.get('source','')
            if os.path.exists(fpath):
                return FileResponse(fpath)
    return {"error": "Photo not found"}

# ── Contacts ────────────────────────────────────
@app.get("/contacts")
async def get_contacts():
    import json
    with open(config.CONTACTS_FILE, 'r') as f:
        data = json.load(f)
    return {"contacts": data['contacts']}

@app.post("/contacts/add")
async def add_contact(req: ContactRequest):
    import json
    with open(config.CONTACTS_FILE, 'r') as f:
        data = json.load(f)

    new_contact = {
        "name"        : req.name,
        "relationship": req.relationship,
        "birthday"    : req.birthday,
        "phone"       : req.phone,
        "notes"       : req.notes
    }
    data['contacts'].append(new_contact)

    with open(config.CONTACTS_FILE, 'w') as f:
        json.dump(data, f, indent=2)

    from ingestion.contacts_ingestor import ContactsIngestor
    ContactsIngestor().ingest()
    return {"message": f"✅ {req.name} added!"}

# ── Emails ──────────────────────────────────────
@app.get("/emails")
async def get_emails():
    results = db.collection.get(where={"type": {"$eq": "email"}})
    emails  = []
    seen    = set()
    for i, meta in enumerate(results['metadatas']):
        subject = meta.get('subject','')
        if subject not in seen:
            seen.add(subject)
            emails.append({
                "subject": subject,
                "sender" : meta.get('sender',''),
                "date"   : meta.get('date',''),
                "account": meta.get('account','personal'),
                "url"    : meta.get('url','')
            })
    return {"emails": emails[:30]}

# ── Reminders ───────────────────────────────────
@app.get("/reminders")
async def get_reminders():
    results = db.collection.get(where={"type": {"$eq": "reminder"}})
    reminders = []
    for i, meta in enumerate(results['metadatas']):
        reminders.append({
            "id"       : results['ids'][i],
            "text"     : meta.get('text',''),
            "remind_at": meta.get('remind_at',''),
            "status"   : meta.get('status','pending')
        })
    return {"reminders": reminders}

@app.post("/reminders/add")
async def add_reminder(req: ReminderRequest):
    r = ReminderEngine()
    r.add_reminder(req.text, req.time)
    return {"message": f"✅ Reminder set: {req.text} at {req.time}"}

# ── Habits ──────────────────────────────────────
@app.get("/habits")
async def get_habits():
    h = HabitTracker()
    return {"habits": h.habits["habits"]}

@app.post("/habits/add")
async def add_habit(req: HabitRequest):
    h = HabitTracker()
    h.add_habit(req.name, req.remind_times)
    return {"message": f"✅ Habit added: {req.name}"}

@app.post("/habits/done")
async def mark_habit_done(req: HabitDoneRequest):
    h      = HabitTracker()
    result = h.mark_done(req.name)
    return result

@app.get("/habits/summary")
async def habits_summary():
    h = HabitTracker()
    return {"summary": h.get_streaks_summary()}

# ── Tasks ───────────────────────────────────────
@app.get("/tasks")
async def get_tasks():
    results = db.collection.get(where={"type": {"$eq": "task"}})
    tasks   = []
    for i, doc in enumerate(results['documents']):
        tasks.append({
            "id"  : results['ids'][i],
            "text": doc[:100]
        })
    return {"tasks": tasks}

# ── Health ──────────────────────────────────────
@app.get("/")
async def root():
    return {"status": "RAG-ai API running ✅"}

@app.get("/health")
async def health():
    return {"status": "ok", "model": config.LLM_MODEL}