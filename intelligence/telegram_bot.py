# intelligence/telegram_bot.py
import sys
import os
import re
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import io
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from google.oauth2.credentials import Credentials
from memory.retriever import Retriever
from memory.conversation_memory import ConversationMemory
from memory.long_term_memory import LongTermMemory
from memory.chroma_store import ChromaStore
from llm.ollama_client import OllamaClient
import config

retriever   = Retriever()
llm         = OllamaClient()
conv_memory = ConversationMemory()
ltm         = LongTermMemory()

SCOPES_DRIVE = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/drive.readonly'
]

CONTACT_KEYWORDS = [
    'friend', 'school friend', 'college friend',
    'family', 'birthday', 'phone', 'contact',
    'who is', 'who are', 'tell me about',
    'mother', 'father', 'sister', 'brother',
    'uncle', 'cousin', 'classmate'
]

# simplified — any "send/show/give me" triggers doc search
DOCUMENT_TRIGGERS = [
    'send me', 'send my', 'give me', 'show me my',
    'get my', 'fetch my', 'my document', 'my card',
    'my certificate', 'my licence', 'my license',
    'my memo', 'my id', 'my proof', 'my file',
    'my adhar', 'my aadhaar', 'my pan', 'my resume',
    'my voter', 'my llr', 'my tc', 'my passport',
    'my marksheet', 'my hallticket', 'my result',
    'my bonafide', 'my caste', 'my income', 'my dob',
    'my driving', 'my inter', 'my 10th', 'my community'
]

PHOTO_KEYWORDS = [
    'photo', 'picture', 'image', 'pic',
    'show me photos', 'show photos',
    'photos of', 'pictures of'
]

OWNER_MAP = {
    'my'    : 'rahul',
    'rahul' : 'rahul',
    'navya' : 'navya',
    'sister': 'navya',
    'ramesh': 'ramesh',
    'father': 'ramesh',
    'dad'   : 'ramesh',
    'kusuma': 'kusuma',
    'kumari': 'kusuma',
    'mother': 'kusuma',
    'mom'   : 'kusuma'
}

STOP_WORDS = {
    'send', 'me', 'my', 'the', 'a', 'an',
    'give', 'show', 'get', 'fetch', 'card',
    'please', 'can', 'you', 'i', 'need',
    'want', 'document', 'file', 'copy'
}

def detect_owner_from_query(query: str) -> str:
    query_lower = query.lower()
    if any(x in query_lower for x in [
        "father's", "dad's", "ramesh's", "ramesh", "nanna"]):
        return "ramesh"
    if any(x in query_lower for x in [
        "mother's", "mom's", "amma's", "kusuma's", "kumari's", "amma"]):
        return "kusuma"
    if any(x in query_lower for x in [
        "sister's", "navya's", "navya", "akka"]):
        return "navya"
    # "my" comes LAST — only matches if no family word found
    return "rahul"

async def send_drive_file(update: Update, query: str) -> bool:
    db      = ChromaStore()
    results = db.collection.get(where={"type": {"$eq": "document"}})
    owner   = detect_owner_from_query(query)

    # extract meaningful words from query
    query_words = set(re.findall(r'\w+', query.lower())) - STOP_WORDS

    seen_files = set()
    best_match = None
    best_score = 0

    for meta in results['metadatas']:
        source    = meta.get('source', '').lower()
        file_id   = meta.get('drive_file_id', '')
        doc_owner = meta.get('owner', 'rahul')

        if not file_id:
            continue
        if file_id in seen_files:
            continue
        if doc_owner != owner:
            continue

        # score by word overlap between query and filename
        source_words = set(re.findall(r'\w+', source)) - STOP_WORDS
        score        = len(query_words & source_words)

        if score > best_score:
            best_score = score
            best_match = meta

    if best_match and best_score > 0:
        seen_files.add(best_match['drive_file_id'])
        try:
            creds = Credentials.from_authorized_user_file(
                config.GMAIL_TOKEN, SCOPES_DRIVE)
            service    = build('drive', 'v3', credentials=creds)
            request    = service.files().get_media(
                fileId=best_match['drive_file_id'])
            buffer     = io.BytesIO()
            downloader = MediaIoBaseDownload(buffer, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
            buffer.seek(0)
            await update.message.reply_document(
                document = buffer,
                filename = best_match.get('source', 'document.pdf')
            )
            return True
        except Exception as e:
            print(f"Drive error: {e}")
    return False

async def send_photos(update: Update, query: str) -> bool:
    query_lower = query.lower()

    # edited photos
    if any(kw in query_lower for kw in ['edited', 'edit']):
        folder = r'D:\projects\RAG-ai\data\images\edited images'
        if os.path.exists(folder):
            files = [f for f in os.listdir(folder)
                    if f.lower().endswith(('.jpg','.jpeg','.png'))][:5]
            for fname in files:
                await update.message.reply_photo(
                    photo=open(os.path.join(folder, fname), 'rb'))
            return len(files) > 0
        return False

    # search ChromaDB
    db          = ChromaStore()
    results     = db.collection.get(where={"type": {"$eq": "photo"}})
    query_words = set(re.findall(r'\w+', query_lower)) - {
        'show', 'me', 'my', 'send', 'photos', 'pictures',
        'photo', 'picture', 'image', 'pic', 'of', 'with'
    }
    sent = 0

    # score each photo
    scored = []
    for i, doc in enumerate(results['documents']):
        meta  = results['metadatas'][i]
        score = sum(1 for w in query_words if w in doc.lower())
        if score > 0:
            scored.append((score, meta))

    scored.sort(key=lambda x: x[0], reverse=True)

    for score, meta in scored[:5]:
        filepath = meta.get('source', '')
        if filepath and os.path.exists(filepath):
            await update.message.reply_photo(
                photo=open(filepath, 'rb'))
            sent += 1

    return sent > 0

    # normal photo search from ChromaDB
    db          = ChromaStore()
    results     = db.collection.get(where={"type": {"$eq": "photo"}})
    query_words = query.lower().split()
    sent        = 0

    for i, doc in enumerate(results['documents']):
        meta = results['metadatas'][i]
        if any(kw in doc.lower() for kw in query_words):
            filepath = meta.get('source', '')
            if filepath and os.path.exists(filepath):
                await update.message.reply_photo(
                    photo=open(filepath, 'rb'))
                sent += 1
            if sent >= 5:
                break
    return sent > 0

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Hi Rahul! I'm your personal RAG-ai assistant.\n\n"
        "I know about your:\n"
        "📧 Emails (personal + work)\n"
        "👥 25 contacts + birthdays\n"
        "📁 Documents (Aadhaar, PAN, resume)\n"
        "📸 514 photos\n"
        "✅ Tasks + reminders\n"
        "🧠 I remember our past conversations\n\n"
        "Commands:\n"
        "/summary — morning brief\n"
        "/remind HH:MM message — set reminder\n"
        "/forget — clear conversation memory\n"
        "/docs — list all your documents\n\n"
        "Ask me anything! 🚀"
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text
    await update.message.reply_text("🤔 Thinking...")

    # detect reminder
    remind_keywords = ['remind me', 'reminder', 'alert me', 'notify me']
    if any(kw in query.lower() for kw in remind_keywords):
        from intelligence.reminder_engine import ReminderEngine
        r = ReminderEngine()
        r.add_reminder(query, "manual")
        await update.message.reply_text(
            f"⏰ Reminder saved: {query}\n\n"
            f"💡 For exact time:\n/remind 18:00 Call mom"
        )
        return

    # detect photo request
    is_photo_query = any(kw in query.lower() for kw in PHOTO_KEYWORDS)
    if is_photo_query:
        await update.message.reply_text("📸 Searching your photos...")
        sent = await send_photos(update, query)
        if sent:
            await update.message.reply_text("✅ Here are your photos!")
        else:
            await update.message.reply_text(
                "I couldn't find matching photos in your data."
            )
        return

    # detect document request
    is_document_query = any(
        trigger in query.lower() for trigger in DOCUMENT_TRIGGERS
    )
    if is_document_query:
        await update.message.reply_text("📁 Searching your documents...")
        sent = await send_drive_file(update, query)
        if sent:
            await update.message.reply_text("✅ Here is your document!")
            return

    # get memory
    recent_conv = conv_memory.get_recent(3)
    facts       = ltm.get_facts()

    # detect contact query
    is_contact_query = any(kw in query.lower() for kw in CONTACT_KEYWORDS)

    if is_contact_query:
        db              = ChromaStore()
        contact_results = db.collection.get(
            where={"type": {"$eq": "contact"}})
        # use ALL contacts as context — never miss a contact
        context_text = "\n\n".join(
            contact_results['documents']) if contact_results['documents'] else ""
        citations    = ["[contacts]"]
    else:
        results      = retriever.search(query, n_results=20)
        context_text = "\n".join([r['text'] for r in results])
        citations    = [r.get('citation', '') for r in results]

    # build context
    full_context = ""
    if facts:
        full_context += f"Long term facts:\n{facts}\n\n"
    if recent_conv:
        full_context += f"Recent conversation:\n{recent_conv}\n\n"
    full_context += f"Relevant data:\n{context_text}"

    answer = llm.chat(query, full_context, citations=citations)

    conv_memory.save_turn(query, answer)
    ltm.extract_and_store(f"Q: {query}\nA: {answer}")

    await update.message.reply_text(answer, parse_mode='HTML')

async def docs_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    db      = ChromaStore()
    results = db.collection.get(where={"type": {"$eq": "document"}})
    seen    = set()
    docs    = []
    for meta in results['metadatas']:
        source = meta.get('source', '')
        owner  = meta.get('owner', 'rahul')
        if source not in seen:
            seen.add(source)
            docs.append(f"📄 {source} [{owner}]")

    msg = "📁 Your documents:\n\n" + \
        "\n".join(docs) if docs else "No documents found."
    await update.message.reply_text(msg)

async def summary_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📊 Generating summary...")
    from intelligence.daily_summary_engine import DailySummaryEngine
    d = DailySummaryEngine()
    await d.send_summary()
    await update.message.reply_text("✅ Summary sent!")

async def remind_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if len(args) < 2:
        await update.message.reply_text(
            "Usage: /remind <time HH:MM> <message>\n"
            "Example: /remind 18:00 Call mom"
        )
        return
    time    = args[0]
    message = " ".join(args[1:])
    from intelligence.reminder_engine import ReminderEngine
    r = ReminderEngine()
    r.add_reminder(message, time)
    await update.message.reply_text(
        f"⏰ Reminder set!\n📝 {message}\n🕐 At {time}"
    )

async def forget_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    db      = ChromaStore()
    results = db.collection.get(
        where={"type": {"$eq": "conversation"}})
    if results['ids']:
        db.collection.delete(ids=results['ids'])
        await update.message.reply_text(
            f"🗑️ Cleared {len(results['ids'])} conversation memories."
        )
    else:
        await update.message.reply_text("No conversation memory to clear.")

def run():
    app = Application.builder().token(
        config.TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start",   start))
    app.add_handler(CommandHandler("summary", summary_command))
    app.add_handler(CommandHandler("remind",  remind_command))
    app.add_handler(CommandHandler("forget",  forget_command))
    app.add_handler(CommandHandler("docs",    docs_command))
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND, handle_message))
    print("🤖 RAG-ai Telegram bot running...")
    app.run_polling()

if __name__ == "__main__":
    run()