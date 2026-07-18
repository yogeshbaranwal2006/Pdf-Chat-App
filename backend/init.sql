-- =====================================================================
-- AI PDF Chat — Raw SQL schema (reference copy of the Alembic migration)
-- =====================================================================
-- This file is NOT required to run the app (Alembic handles migrations
-- automatically via `alembic upgrade head` / the backend Docker CMD).
-- It's provided so you can:
--   1. Inspect the schema quickly in psql or pgAdmin without reading Python
--   2. Manually create the schema on a fresh DB if you ever skip Alembic
--   3. Run ad-hoc queries (see examples at the bottom) to check users,
--      uploaded PDFs, chats, and messages directly in Postgres.
--
-- Usage:
--   psql -U pdfchat -d pdfchat_db -f init.sql
--   (or paste sections into pgAdmin's Query Tool / Adminer's SQL command box)
-- =====================================================================

-- ---------- ENUM TYPES ----------
DO $$ BEGIN
    CREATE TYPE user_role AS ENUM ('admin', 'user');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE pdf_status AS ENUM ('processing', 'ready', 'failed');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE message_role AS ENUM ('user', 'assistant');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- ---------- USERS ----------
CREATE TABLE IF NOT EXISTS users (
    id               UUID PRIMARY KEY,
    email            VARCHAR(255) NOT NULL UNIQUE,
    full_name        VARCHAR(255) NOT NULL,
    hashed_password  VARCHAR(255) NOT NULL,
    role             user_role NOT NULL DEFAULT 'user',
    is_active        BOOLEAN NOT NULL DEFAULT TRUE,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_users_email ON users (email);

-- ---------- PDFS ----------
CREATE TABLE IF NOT EXISTS pdfs (
    id               UUID PRIMARY KEY,
    owner_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    filename         VARCHAR(255) NOT NULL,
    display_name     VARCHAR(255) NOT NULL,
    file_path        VARCHAR(512) NOT NULL,
    collection_name  VARCHAR(255) NOT NULL UNIQUE,
    page_count       INTEGER DEFAULT 0,
    status           pdf_status NOT NULL DEFAULT 'processing',
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------- CHATS ----------
CREATE TABLE IF NOT EXISTS chats (
    id          UUID PRIMARY KEY,
    owner_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title       VARCHAR(255) DEFAULT 'New Chat',
    pdf_ids     TEXT[] DEFAULT '{}',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------- MESSAGES ----------
CREATE TABLE IF NOT EXISTS messages (
    id          UUID PRIMARY KEY,
    chat_id     UUID NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    role        message_role NOT NULL,
    content     TEXT NOT NULL,
    sources     JSON,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- =====================================================================
-- Handy inspection queries — run these in psql / pgAdmin / Adminer
-- =====================================================================

-- List every registered user (id, email, role, active flag, created date):
-- SELECT id, email, full_name, role, is_active, created_at FROM users ORDER BY created_at;

-- Find a specific user by email (to eyeball the bcrypt hash etc.):
-- SELECT * FROM users WHERE email = 'demo@example.com';

-- Count users per role:
-- SELECT role, COUNT(*) FROM users GROUP BY role;

-- List all PDFs with their processing status, per owner:
-- SELECT p.display_name, p.status, p.page_count, u.email AS owner
-- FROM pdfs p JOIN users u ON u.id = p.owner_id
-- ORDER BY p.created_at DESC;

-- List chats with message counts:
-- SELECT c.title, COUNT(m.id) AS message_count, c.updated_at
-- FROM chats c LEFT JOIN messages m ON m.chat_id = c.id
-- GROUP BY c.id ORDER BY c.updated_at DESC;

-- View a full conversation in order:
-- SELECT role, content, created_at FROM messages
-- WHERE chat_id = '<paste-chat-uuid-here>' ORDER BY created_at;
