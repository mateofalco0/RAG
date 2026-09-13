# RAG Project

A Retrieval-Augmented Generation (RAG) system for asking questions over your
own documents (PDF and Markdown). Every answer cites the exact file and chunk
it came from, so you can verify where the information came from.

## What this project actually does

1. You give it documents (PDFs, Markdown notes).
2. It splits each document into small pieces of text ("chunks") and converts
   each chunk into a numeric vector ("embedding") that captures its meaning.
3. It stores those chunks and vectors in a Postgres database (Supabase).
4. When you ask a question, it converts your question into a vector too,
   finds the stored chunks whose vectors are mathematically closest to it,
   and asks an LLM (Gemini) to answer using only those chunks — citing which
   file and chunk each part of the answer came from.

This means the model never "makes things up" from general knowledge — it can
only answer using the documents you gave it, and it always tells you where
each claim came from.

## Architecture

```
                     ┌─────────────────────┐
  Browser  ────────► │  React frontend      │
  (localhost:5173)   │  (chat + doc manager)│
                     └──────────┬───────────┘
                                │ HTTP (JSON)
                                ▼
                     ┌─────────────────────┐
                     │  FastAPI backend     │
  Terminal ─────────►│  (localhost:8000)    │
  (ingest.py/query.py)└─────────┬───────────┘
                                │
                  ┌─────────────┴─────────────┐
                  ▼                           ▼
          ┌───────────────┐          ┌────────────────────┐
          │   Gemini API   │          │  Supabase (Postgres │
          │ (embeddings +  │          │   + pgvector)       │
          │  chat answers) │          │  stores chunks +    │
          └───────────────┘          │  their embeddings   │
                                      └────────────────────┘
```

Two ways to use the system: a terminal CLI (`ingest.py` / `query.py`) or the
React web app talking to the FastAPI backend. Both share the exact same
underlying Python code, so behavior is identical either way.

## Tech stack

- **Python 3.11+** — backend language
- **FastAPI** — HTTP API layer
- **google-generativeai (Gemini)** — embeddings (`gemini-embedding-001`) and
  chat generation (`gemini-flash-latest`)
- **Supabase (Postgres + pgvector)** — stores chunks and their embeddings,
  and performs the similarity search
- **pypdf** — extracts text from PDF files
- **React + Vite + TypeScript** — frontend chat and document manager

No LangChain or similar framework is used — every step (chunking, calling
the embeddings API, calling the chat API, querying the vector store) is
plain, explicit code, so it's easy to read and modify.

## Project structure

```
RAG/
├── supabase/
│   └── schema.sql              # Run this once in the Supabase SQL editor
├── backend/
│   ├── app/
│   │   ├── config.py            # Reads all settings from environment variables
│   │   ├── embeddings.py        # The only file that talks to the Gemini API
│   │   ├── chunking.py          # Splits text into overlapping chunks
│   │   ├── loaders.py           # Reads PDF/Markdown files into chunk records
│   │   ├── ingestion.py         # Shared "ingest one file" logic (used by CLI and API)
│   │   ├── vectorstore.py       # All reads/writes to Supabase
│   │   ├── prompts.py           # Builds the citation-enforcing prompt
│   │   ├── main.py              # FastAPI app (CORS + routes)
│   │   └── routes/
│   │       ├── chat.py          # POST /api/chat
│   │       └── documents.py     # GET/POST/DELETE /api/documents
│   ├── api/index.py             # Vercel serverless entry point (re-exports app.main:app)
│   ├── vercel.json              # Routes all /api/* requests to that one function
│   ├── ingest.py                # CLI: bulk-ingest everything in documents/
│   ├── query.py                 # CLI: interactive question/answer loop
│   ├── documents/               # Put your PDF/Markdown files here for ingest.py
│   └── eval/
│       ├── eval_set.json        # Questions + expected source/snippet
│       └── evaluate.py          # Measures retrieval accuracy (recall@k)
└── frontend/
    └── src/
        ├── api.ts                # All fetch() calls to the backend live here
        ├── App.tsx
        └── components/
            ├── ChatWindow.tsx
            ├── MessageBubble.tsx
            └── DocumentManager.tsx
```

## Setup

### 1. Create a Supabase project

1. Go to [supabase.com](https://supabase.com) and create a new project.
2. Open **SQL Editor**, paste the entire contents of `supabase/schema.sql`,
   and run it. When prompted about Row Level Security, choose **enable
   RLS** — the backend uses the `service_role` key, which always bypasses
   RLS, so this only blocks access from anywhere else.
3. Go to **Project Settings → General** and copy the **Project URL**.
4. Go to **Project Settings → API Keys** and copy the **secret /
   `service_role`** key (not the `anon`/`publishable` one — that one is
   meant for browsers and must never be used here).

### 2. Get a Gemini API key

Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey), sign
in, and create a key. The free tier is enough for development.

### 3. Configure the backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `backend/.env` and fill in `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, and
`GEMINI_API_KEY`.

### 4. Configure the frontend

```bash
cd frontend
npm install
cp .env.example .env
```

The default `VITE_API_URL=http://localhost:8000` works for local
development as-is.

## Running everything locally

Two processes need to run at the same time, in two separate terminals.

**Start the backend:**

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

**Start the frontend** (in a second terminal):

```bash
cd frontend
npm run dev
```

Then open **http://localhost:5173** in your browser.

**To stop either one:** go to its terminal and press `Ctrl+C`. If a server
was started in the background and you don't have its terminal window open
anymore, find and stop it with:

```bash
lsof -i :8000   # find the backend's process ID (PID)
lsof -i :5173   # find the frontend's process ID (PID)
kill <PID>      # stop it
```

## Using the CLI instead of the web app

Everything the web app does, the terminal scripts can also do, without
needing the frontend or even the API running:

```bash
cd backend
source .venv/bin/activate

# Put PDF/Markdown files in backend/documents/, then:
python ingest.py

# Ask questions interactively:
python query.py
```

`ingest.py` is idempotent: running it again on an unchanged file does
nothing, and running it on a changed file replaces its old chunks instead of
duplicating them. This is tracked via a content hash stored in the
`ingested_files` table.

## Choosing `CHUNK_SIZE` and `CHUNK_OVERLAP`

These live in `backend/.env` and control how documents get split before
being embedded and stored.

**`CHUNK_SIZE`** (default `1000` characters) is the target size of each
piece of text.

- **Too small** (e.g. 200): sentences and ideas get cut mid-thought, so each
  chunk often lacks the context needed to fully answer a question on its
  own. It also multiplies the number of chunks (and therefore the number of
  embedding API calls and stored rows) for the same document, increasing
  ingestion time and storage cost.
- **Too large** (e.g. 4000+): each chunk mixes multiple topics together.
  Since one embedding vector has to represent the *entire* chunk's meaning,
  mixing topics makes that vector a blurry average — retrieval becomes less
  precise because a chunk about "pricing" that also contains three
  unrelated paragraphs won't match a pricing question as strongly as it
  should. Large chunks also mean more (possibly irrelevant) text gets sent
  to the LLM per retrieved chunk, increasing answer generation cost and
  making the model more likely to get distracted by irrelevant content.
- **In practice**: 500–1500 characters is a reasonable starting range for
  prose documents. Use `eval/evaluate.py` (see below) to measure whether a
  change actually helps for your specific documents instead of guessing.

**`CHUNK_OVERLAP`** (default `200` characters) is how much of the end of one
chunk is repeated at the start of the next one.

- **Too little/no overlap**: a sentence or idea that happens to fall right
  on a chunk boundary gets split in half, and neither resulting chunk
  contains the complete thought — retrieval can miss it entirely.
- **Too much overlap** (e.g. more than half of `CHUNK_SIZE`): the same text
  gets stored and embedded multiple times, wasting storage and embedding
  API calls without adding much benefit.
- **In practice**: 10–20% of `CHUNK_SIZE` is a common default.

## Evaluating retrieval quality

`backend/eval/eval_set.json` holds a list of test questions, each with the
filename and a text snippet that should appear in the chunk that correctly
answers it:

```json
{
  "question": "What vector store does this project use?",
  "expected_source": "sample.md",
  "expected_snippet": "pgvector"
}
```

Run it with:

```bash
cd backend
source .venv/bin/activate
python -m eval.evaluate
```

It reports, for each question, whether the expected chunk showed up in the
top-`TOP_K` search results (and at what rank), plus an overall hit rate.
Use this to compare configurations — e.g. does raising `TOP_K` from 5 to 8,
or changing `CHUNK_SIZE`, improve the hit rate for your real documents?

## API reference

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/chat` | `{ "question": "..." }` → `{ "answer": "...", "sources": [...] }` |
| `GET` | `/api/documents` | List ingested files with chunk counts |
| `POST` | `/api/documents` | Upload a file (`multipart/form-data`, field name `file`) |
| `DELETE` | `/api/documents/{source}` | Remove a file and all its chunks |

## Security notes

- The `SUPABASE_SERVICE_KEY` and `GEMINI_API_KEY` are secrets. They live
  only in `backend/.env`, which is git-ignored and must never be committed
  or shared.
- The frontend never talks to Supabase or Gemini directly — it only calls
  the FastAPI backend, which is the only place holding those secrets.
