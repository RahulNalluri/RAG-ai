# RAG-ai (Memora)

RAG-ai is a local-first personal assistant prototype. It ingests supported personal information, indexes it in ChromaDB, retrieves relevant context, and uses a language model to answer questions through a web interface.

## Features

- Retrieval-augmented chat over indexed documents and supported personal sources
- FastAPI backend with document, contact, email, reminder, and habit endpoints
- Next.js frontend for chat, uploads, and personal information panels
- Local vector storage with ChromaDB and local model integration through Ollama
- Ingestion modules for documents and integrations such as Gmail, Drive, contacts, and WhatsApp exports

## Architecture

1. Ingestion modules read source data and split text into chunks.
2. The embedder creates vectors and ChromaDB stores vectors, text, and metadata.
3. The retriever combines vector search with keyword reranking.
4. The FastAPI service passes retrieved context to Ollama and returns answers.
5. The Next.js app communicates with the API.

## Project layout

```text
api/              FastAPI application
automation/       Folder and scheduled jobs
data/demo/        Fictional example data formats
ingestion/        Source importers and processors
intelligence/     Reminders, habits, summaries, and task utilities
llm/              Ollama client
memory/           Embedding, retrieval, and ChromaDB storage
my-app/           Next.js frontend
```

Personal files under `data/`, ChromaDB contents, local credentials, and local-only notes are excluded from Git. See [`data/demo/README.md`](data/demo/README.md) for the safe example formats.

## Requirements

- Python 3.10 or later
- Node.js and npm
- Ollama installed locally, with the configured models available
- Google OAuth credentials only for the Google integrations you choose to use

## Local setup

### Backend

From the repository root, create and activate a virtual environment, then install the Python packages:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a local `.env` for optional integration settings. Keep it private. Google OAuth client credentials belong in the expected local credentials file and must never be committed. Start the API with:

```powershell
uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend

In another terminal:

```powershell
cd my-app
npm ci
npm run dev
```

Open `http://localhost:3000`. The frontend currently expects the API at `http://localhost:8000`; production hosting requires configuring the frontend API URL and deploying the backend separately.

## Data and privacy

This project can process highly sensitive personal information. Use fictional samples for demonstrations. Keep real documents, photos, contacts, exported chats, OAuth tokens, `.env` files, and the ChromaDB database out of source control. Review `git status` before every push. If a secret has ever been committed, remove it from Git history and rotate/revoke it; adding it to `.gitignore` does not erase it from previous commits.

## GitHub

Create an empty repository on GitHub, then run these commands from this project root:

```powershell
git add .gitignore README.md api automation config.py ingest_all.py ingestion intelligence llm memory requirements.txt my-app data/demo
git status
git commit -m "Prepare RAG-ai for GitHub"
git branch -M main
git remote add origin https://github.com/USERNAME/REPOSITORY.git
git push -u origin main
```

Replace `USERNAME/REPOSITORY` with the GitHub repository path. Inspect `git status` before committing; the ignore rules are intended to keep personal data, credentials, generated files, and the two local notes out of the commit.

## Deployment

The repository is a local prototype, not a ready-made cloud deployment. The frontend and API need separate hosting/configuration, and the API also depends on model availability and persistent storage. Do not publish personal data or credentials as part of deployment. Configure secrets and durable storage in the hosting platform before exposing the service.
