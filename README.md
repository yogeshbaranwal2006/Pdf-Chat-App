# 🤖 AI PDF Chat — RAG Application

Production-ready PDF Q&A system using Retrieval-Augmented Generation with real-time streaming responses and source citations.

## 🎯 Overview

Built RAG-based PDF Q&A system using **Sentence-Transformers all-MiniLM-L6-v2** (6-layer BERT, 384-dim embeddings) and **Google Gemini Flash LLM** for streaming AI responses. Implements **ChromaDB vector DB** with HNSW indexing for semantic search, processing PDFs via PyMuPDF extraction, text chunking (1000 chars, 150 overlap), and cosine similarity retrieval.

## 🚀 Tech Stack

**Backend**: FastAPI, PostgreSQL, SQLAlchemy (async), Alembic  
**AI/ML**: Sentence-Transformers (BERT), ChromaDB (HNSW), Google Gemini Flash, PyMuPDF  
**Frontend**: React 18, TypeScript, Tailwind CSS, shadcn/ui (AI-designed)  
**Auth**: JWT tokens, bcrypt hashing, rate limiting (60 req/min)  
**DevOps**: Docker, Docker Compose

## 🧠 ML Architecture

**Pipeline**: PDF Upload → PyMuPDF Extraction → Text Chunking → BERT Embeddings (384-dim) → ChromaDB Storage (HNSW) → Semantic Search (Cosine Similarity) → Gemini LLM Generation → Streaming Response

**Models**:
- **Embeddings**: all-MiniLM-L6-v2 (22.7M params, 6 BERT layers, 12 attention heads)
- **Vector DB**: ChromaDB with HNSW indexing (graph-based approximate nearest neighbor)
- **LLM**: Gemini Flash (40+ transformer layers, Mixture of Experts, streaming inference)

## ⚡ Quick Start

```bash
# 1. Setup environment
cp backend/.env.example backend/.env
# Edit backend/.env: Set JWT_SECRET_KEY and GEMINI_API_KEY

# 2. Start services
docker compose up --build

# 3. Access
Frontend: http://localhost:5173
Backend API: http://localhost:8000/api/docs
pgAdmin: http://localhost:5050

# 4. Seed demo users (optional)
docker compose exec backend python seed.py
# Login: demo@example.com / Demo@1234
```

## 📁 Project Structure

```
pdf-chat-app/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py                    # Dependency injection (auth, services)
│   │   │   └── routers/
│   │   │       ├── auth.py                # Login, signup, refresh, logout
│   │   │       ├── users.py               # User profile management
│   │   │       ├── pdfs.py                # PDF upload, list, rename, delete
│   │   │       └── chats.py               # Chat CRUD, ask question (SSE)
│   │   ├── core/
│   │   │   ├── config.py                  # Environment settings (Pydantic)
│   │   │   ├── security.py                # JWT, bcrypt, password hashing
│   │   │   └── logging_config.py          # Logging setup
│   │   ├── db/
│   │   │   ├── base.py                    # SQLAlchemy declarative base
│   │   │   └── session.py                 # Async database session factory
│   │   ├── models/
│   │   │   ├── user.py                    # User model (enum: UserRole)
│   │   │   ├── pdf.py                     # PDF model (enum: PDFStatus)
│   │   │   ├── chat.py                    # Chat model
│   │   │   └── message.py                 # Message model (enum: MessageRole)
│   │   ├── schemas/
│   │   │   ├── auth.py                    # Login/signup request/response
│   │   │   ├── user.py                    # User schemas (Pydantic)
│   │   │   ├── pdf.py                     # PDF schemas
│   │   │   └── chat.py                    # Chat/message schemas
│   │   ├── repositories/
│   │   │   ├── user_repository.py         # User DB operations
│   │   │   ├── pdf_repository.py          # PDF DB operations
│   │   │   ├── chat_repository.py         # Chat DB operations
│   │   │   └── message_repository.py      # Message DB operations
│   │   ├── services/
│   │   │   ├── auth_service.py            # Authentication logic
│   │   │   ├── pdf_service.py             # PDF upload/validation/storage
│   │   │   ├── rag_service.py             # 🧠 ML PIPELINE (extraction, chunking, embeddings, retrieval, LLM)
│   │   │   └── chat_service.py            # Chat management, question answering
│   │   ├── middleware/
│   │   │   └── rate_limit.py              # SlowAPI rate limiting (60 req/min)
│   │   ├── uploads/                       # 📄 Uploaded PDFs (user-id/pdf-id.pdf)
│   │   ├── chroma_store/                  # 💾 ChromaDB vector storage (HNSW index)
│   │   └── main.py                        # FastAPI app entrypoint
│   ├── alembic/
│   │   ├── versions/
│   │   │   └── 0001_initial_schema.py     # Initial DB migration
│   │   ├── env.py                         # Alembic environment config
│   │   └── script.py.mako                 # Migration template
│   ├── scripts/
│   │   ├── view_users.py                  # CLI: List/view/check users
│   │   └── vector_db_pipeline.py          # Standalone RAG pipeline demo
│   ├── alembic.ini                        # Alembic configuration
│   ├── Dockerfile                         # Backend container image
│   ├── requirements.txt                   # Python dependencies
│   ├── seed.py                            # Demo user seeding script
│   ├── init.sql                           # Raw SQL schema (reference)
│   ├── inspect_chroma.py                  # ChromaDB inspection tool
│   └── .env.example                       # Environment template
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ui/                        # shadcn/ui components (button, input, etc.)
│   │   │   ├── Header.tsx                 # App header with nav
│   │   │   ├── PDFList.tsx                # PDF management sidebar
│   │   │   ├── ChatSidebar.tsx            # Chat history sidebar
│   │   │   └── MessageBubble.tsx          # Chat message display
│   │   ├── context/
│   │   │   ├── AuthContext.tsx            # Auth state management
│   │   │   └── ThemeProvider.tsx          # Dark/light theme
│   │   ├── hooks/
│   │   │   ├── useAuth.ts                 # React Query: auth hooks
│   │   │   ├── usePDFs.ts                 # React Query: PDF hooks
│   │   │   └── useChats.ts                # React Query: chat hooks
│   │   ├── pages/
│   │   │   ├── Login.tsx                  # Login page
│   │   │   ├── Signup.tsx                 # Signup page
│   │   │   ├── Dashboard.tsx              # Main dashboard
│   │   │   ├── Chat.tsx                   # Chat interface (SSE streaming)
│   │   │   └── Profile.tsx                # User profile
│   │   ├── lib/
│   │   │   ├── api.ts                     # Axios client with JWT interceptor
│   │   │   ├── types.ts                   # TypeScript interfaces
│   │   │   └── utils.ts                   # Helper functions
│   │   ├── App.tsx                        # Root component
│   │   └── main.tsx                       # React entry point
│   ├── public/                            # Static assets
│   ├── Dockerfile                         # Frontend container (nginx)
│   ├── nginx.conf                         # Nginx config for React SPA
│   ├── package.json                       # Node dependencies
│   ├── tsconfig.json                      # TypeScript config
│   └── .env.example                       # Frontend environment template
│
├── docker-compose.yml                     # Multi-container orchestration
├── .gitignore                             # Git ignore rules
└── README.md                              # This file
```

**Key Files for ML/AI**:
- `backend/app/services/rag_service.py` - Complete RAG pipeline (PyMuPDF, BERT, ChromaDB, Gemini)
- `backend/app/chroma_store/` - Vector database storage
- `backend/app/uploads/` - PDF file storage

## 🔑 Environment Variables

**Backend (.env)**:
```bash
DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/pdfchat_db
JWT_SECRET_KEY=<generate with: openssl rand -hex 32>
GEMINI_API_KEY=<get from https://aistudio.google.com>
GEMINI_MODEL=gemini-flash-latest
MAX_UPLOAD_SIZE_MB=25
EMBEDDING_MODEL=all-MiniLM-L6-v2
RATE_LIMIT_PER_MINUTE=60
```

**Frontend (.env)**:
```bash
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

## 🔬 How RAG Works

**1. Ingestion**:
```
PDF → PyMuPDF Extract → Chunk (1000 chars, 150 overlap) 
    → BERT Encode (384-dim vectors) → ChromaDB Store (HNSW index)
```

**2. Retrieval**:
```
User Question → BERT Encode → Cosine Similarity Search 
    → Top-5 Chunks → Build Prompt
```

**3. Generation**:
```
Prompt (Retrieved Context + History + Question) → Gemini LLM 
    → Stream Tokens → Display with Citations
```

## 📊 Database Schema

- **users**: id, email, hashed_password, role, timestamps
- **pdfs**: id, owner_id, filename, file_path, collection_name, status, page_count
- **chats**: id, owner_id, title, pdf_ids (array)
- **messages**: id, chat_id, role, content, sources (JSON)

## 🛠️ API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/signup` | Register user |
| POST | `/api/v1/auth/login` | Login (JWT tokens) |
| POST | `/api/v1/pdfs` | Upload PDF |
| GET | `/api/v1/pdfs` | List PDFs |
| POST | `/api/v1/chats` | Create chat |
| POST | `/api/v1/chats/{id}/ask` | Ask question (SSE stream) |

**Full docs**: http://localhost:8000/api/docs

## 🔒 Security

- Bcrypt password hashing (passlib)
- JWT access/refresh tokens (python-jose)
- Rate limiting: 60 req/min per IP (slowapi)
- PDF validation: MIME type, magic bytes, size checks
- Owner-scoped queries (users only see their data)

## 🚀 Production Deployment

**Recommended Platforms**: AWS ECS, Railway, DigitalOcean, Render

**Key Changes**:
1. Set `ENVIRONMENT=production`
2. Use managed PostgreSQL (RDS, DigitalOcean DB)
3. Store PDFs + ChromaDB on S3/EFS
4. Upgrade Gemini to paid tier (20 req/day → 1000+ RPM)
5. Enable HTTPS with SSL certificates
6. Add background task queue (Celery) for PDF processing

## 🐛 Troubleshooting

**"Something went wrong while streaming"**: Gemini API quota exceeded (20 req/day free tier). Wait 24 hours or upgrade.

**Database connection refused**: Wait 10-15s for PostgreSQL healthcheck on first run.

**PDF upload fails**: Check file size (<25MB), valid PDF format, disk space.

## 📝 License

MIT License - Open Source

## 🙏 Acknowledgments

**UI Design**: AI-assisted (Claude/ChatGPT)  
**Tech**: Sentence-Transformers, ChromaDB, Google Gemini, FastAPI

---

**Built with ❤️ using AI/ML technologies**
