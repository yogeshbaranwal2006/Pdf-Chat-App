# AI PDF Chat — Production-Ready RAG SaaS Application

A full-stack application that lets users upload PDFs and chat with them using a
Retrieval-Augmented Generation (RAG) pipeline, with streaming answers and page-level
source citations.

**Stack**
- Frontend: React 18 + TypeScript + Tailwind CSS + shadcn/ui + React Query
- Backend: FastAPI + SQLAlchemy (async) + PostgreSQL + Alembic
- AI: PyMuPDF (extraction) → chunking → Sentence-Transformers embeddings → ChromaDB (vector store) → Gemini (LLM)
- Auth: JWT access/refresh tokens, bcrypt password hashing

---

## 1. Project Structure

```
pdf-chat-app/
├── backend/
│   ├── app/
│   │   ├── api/routers/       # auth, users, pdfs, chats
│   │   ├── core/               # config, security, logging
│   │   ├── db/                 # session, declarative base
│   │   ├── models/              # SQLAlchemy models
│   │   ├── schemas/             # Pydantic v2 schemas
│   │   ├── repositories/        # DB access layer
│   │   ├── services/            # business logic (auth, pdf, rag, chat)
│   │   └── main.py              # FastAPI app entrypoint
│   ├── alembic/                 # migrations
│   ├── scripts/                 # view_users.py, vector_db_pipeline.py
│   ├── init.sql                 # raw SQL schema + inspection queries
│   ├── seed.py                  # demo user seeding
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/          # UI + app components (shadcn-style)
│   │   ├── context/              # Auth + Theme providers
│   │   ├── hooks/                 # React Query hooks
│   │   ├── pages/                 # Login, Signup, Dashboard, Chat, Profile
│   │   └── lib/                    # axios client, types, utils
│   ├── Dockerfile
│   ├── nginx.conf
│   └── .env.example
├── docker-compose.yml
└── README.md
```

---

## 2. Quick Start (Docker Compose — recommended)

### Prerequisites
- Docker & Docker Compose installed
- A [Gemini API key](https://aistudio.google.com/app/apikey) (free tier available)

### Steps

1. **Configure environment variables**

   ```bash
   cp backend/.env.example backend/.env
   cp frontend/.env.example frontend/.env
   ```

   Edit `backend/.env` and set at minimum:
   ```
   JWT_SECRET_KEY=<generate a long random string>
   GEMINI_API_KEY=<your Gemini API key>
   ```

2. **Build and start all services**

   ```bash
   docker compose up --build
   ```

   This starts:
   - PostgreSQL on `localhost:5432`
   - FastAPI backend on `localhost:8000` (migrations run automatically on startup)
   - React frontend on `localhost:5173`

3. **(Optional) Seed demo users**

   ```bash
   docker compose exec backend python seed.py
   ```
   Creates:
   - `admin@example.com` / `Admin@123` (admin role)
   - `demo@example.com` / `Demo@1234` (user role)

4. **Open the app**

   Visit `http://localhost:5173`, sign up (or log in with a seeded account), upload a PDF,
   start a new chat, attach the PDF, and start asking questions.

5. **API docs**

   Interactive Swagger UI is available at `http://localhost:8000/api/docs`.

---

## 3. Running Locally Without Docker

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env: point DATABASE_URL/SYNC_DATABASE_URL at a local Postgres instance,
# and set JWT_SECRET_KEY + GEMINI_API_KEY.

# Make sure PostgreSQL is running and the database in .env exists, e.g.:
#   createdb pdfchat_db

alembic upgrade head
python seed.py                  # optional
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env            # VITE_API_BASE_URL=http://localhost:8000/api/v1
npm run dev
```

Visit `http://localhost:5173`.

---

## 4. Environment Variables Reference

### Backend (`backend/.env`)

| Variable | Description |
|---|---|
| `DATABASE_URL` | Async SQLAlchemy connection string (asyncpg) |
| `SYNC_DATABASE_URL` | Sync connection string used by Alembic |
| `JWT_SECRET_KEY` | Secret used to sign JWTs — **change in production** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime |
| `GEMINI_API_KEY` | Google Gemini API key |
| `GEMINI_MODEL` | Gemini model name (default `gemini-1.5-flash`) |
| `CORS_ORIGINS` | Comma-separated list of allowed origins |
| `UPLOAD_DIR` | Directory where uploaded PDFs are stored |
| `CHROMA_PERSIST_DIR` | Directory for the ChromaDB persistent store |
| `MAX_UPLOAD_SIZE_MB` | Max PDF upload size |
| `EMBEDDING_MODEL` | Sentence-Transformers model name |
| `RATE_LIMIT_PER_MINUTE` | Requests/minute per client IP |

### Frontend (`frontend/.env`)

| Variable | Description |
|---|---|
| `VITE_API_BASE_URL` | Base URL of the backend API (e.g. `http://localhost:8000/api/v1`) |

---

## 5. How the RAG Pipeline Works

1. **Upload** — user uploads a PDF via `POST /api/v1/pdfs`. The file is validated
   (MIME type, magic bytes, size limit) and saved to disk.
2. **Extraction** — `PyMuPDF` extracts text per page.
3. **Chunking** — page text is split into ~1000-character overlapping chunks, tagged
   with their source page number.
4. **Embedding** — chunks are embedded with a `sentence-transformers` model
   (`all-MiniLM-L6-v2` by default).
5. **Storage** — embeddings are stored in a per-PDF **ChromaDB** collection
   (persisted to disk).
6. **Chat** — when a user asks a question in a chat that has PDFs attached, the
   question is embedded and the top-k most similar chunks across all attached PDFs'
   collections are retrieved.
7. **Generation** — retrieved chunks + recent conversation history are assembled
   into a prompt and sent to **Gemini**, which is instructed to answer only from the
   provided excerpts. The response is streamed back to the client over SSE.
8. **Citations** — each answer is returned with the source PDF name and page number
   for every chunk that was used, so the user can verify the answer.
9. **Persistence** — every user message and assistant answer (with citations) is
   saved to Postgres so chat history survives page reloads and logins.

---

## 6. Database Schema

- **users** — id, email, full_name, hashed_password, role, is_active, timestamps
- **pdfs** — id, owner_id, filename, display_name, file_path, collection_name, page_count, status, timestamps
- **chats** — id, owner_id, title, pdf_ids (array), timestamps
- **messages** — id, chat_id, role, content, sources (JSON), created_at

Migrations live in `backend/alembic/versions/`. To create a new migration after
changing a model:

```bash
cd backend
alembic revision --autogenerate -m "describe your change"
alembic upgrade head
```

---

## 7. Security Notes

- Passwords are hashed with bcrypt (via `passlib`).
- JWT access tokens are short-lived; refresh tokens are used to silently renew them
  (handled automatically by the frontend's axios interceptor).
- All PDF/chat endpoints are scoped to `owner_id` — users can only see their own data.
- File uploads are validated by MIME type, magic bytes, and size before being written to disk.
- `slowapi` provides per-IP rate limiting on all endpoints.
- Role-based access (`admin`/`user`) is modeled on the `users` table and enforced via
  the `get_current_admin` dependency for any future admin-only routes.

---

## 8. Production Considerations

- Swap the stateless-JWT logout for a server-side revocation list (e.g. Redis) if you
  need immediate token invalidation.
- Put the backend behind a reverse proxy (nginx/Traefik) with TLS termination.
- Use a managed Postgres instance and back up the `pdfchat_chroma` volume (vector
  store) alongside your database.
- Consider moving PDF ingestion to a background task queue (Celery/RQ) for large
  files so uploads return immediately while processing continues.

---

## 9. Viewing / Authenticating Users in Postgres

Three ways to inspect the `users` table (and everything else in the DB):

**A. pgAdmin (GUI, already wired into docker-compose)**

```bash
docker compose up -d db pgadmin
```
Open `http://localhost:5050`, log in with `PGADMIN_DEFAULT_EMAIL` /
`PGADMIN_DEFAULT_PASSWORD` from your `.env` (defaults: `admin@pdfchat.local` /
`admin123`), then add a new server with:
- Host: `db`
- Port: `5432`
- Username/Password/Database: whatever's in `backend/.env` (`POSTGRES_USER`, etc.)

**B. Adminer (lightweight GUI alternative)** — also in docker-compose on port `8080`
if you'd rather use that instead of pgAdmin.

**C. `init.sql`** — `backend/init.sql` contains the raw table definitions plus a set
of ready-to-run inspection queries (list all users, find a user by email, count
users by role, etc.) that you can paste into pgAdmin/Adminer's query box or run with:
```bash
docker compose exec -T db psql -U pdfchat -d pdfchat_db -f - < backend/init.sql
```

**D. CLI script** — `backend/scripts/view_users.py` talks to the DB the same way the
app does (through SQLAlchemy), and can also verify a login against the stored bcrypt
hash:
```bash
cd backend
python scripts/view_users.py list
python scripts/view_users.py show demo@example.com
python scripts/view_users.py check-login demo@example.com "Demo@1234"
```

---

## 10. Standalone Vector DB Pipeline (start to end)

`backend/scripts/vector_db_pipeline.py` runs the entire RAG ingestion + retrieval
pipeline against a single PDF, completely independently of Postgres/FastAPI — handy
for testing or demoing just the AI layer.

```bash
cd backend
pip install -r requirements.txt   # if not already done

# Extract -> chunk -> embed -> store -> retrieve -> ask Gemini, all in one command:
python scripts/vector_db_pipeline.py ingest-and-ask /path/to/file.pdf "What is this document about?"

# Or split into steps:
python scripts/vector_db_pipeline.py ingest /path/to/file.pdf
python scripts/vector_db_pipeline.py query /path/to/file.pdf "What is the refund policy?"
```

It prints progress at every stage (pages extracted, chunks created, vectors stored,
top-k retrieved chunks with similarity scores, and the final Gemini answer), and
persists its vector store to `backend/chroma_store_standalone/` (separate from the
app's own store, so it won't interfere with data uploaded through the UI).

