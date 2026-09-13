-- ============================================================
-- Schema for the RAG system (Supabase + pgvector)
-- Paste this ENTIRE file into the Supabase SQL Editor and run it.
-- ============================================================

-- 1. Enable the pgvector extension (once per project)
create extension if not exists vector;

-- 2. Main table: each row is ONE CHUNK of a document
create table if not exists documents (
  id bigserial primary key,
  content text not null,
  metadata jsonb not null default '{}'::jsonb,
  -- 768 = output dimension of Gemini's text-embedding-004 model
  embedding vector(768) not null,
  created_at timestamptz not null default now()
);

-- 3. Index for fast (approximate) similarity search
create index if not exists documents_embedding_idx
  on documents using ivfflat (embedding vector_cosine_ops)
  with (lists = 100);

-- 4. Index to quickly find rows by source file (used when deleting/replacing)
create index if not exists documents_metadata_source_idx
  on documents ((metadata->>'source'));

-- 5. Tracking table for idempotency: one hash per already-ingested file
create table if not exists ingested_files (
  source text primary key,
  file_hash text not null,
  chunk_count int not null,
  ingested_at timestamptz not null default now()
);

-- 6. Function that performs the similarity search (called by the backend via RPC)
create or replace function match_documents (
  query_embedding vector(768),
  match_count int default 5,
  filter jsonb default '{}'::jsonb
) returns table (
  id bigint,
  content text,
  metadata jsonb,
  similarity float
)
language plpgsql
as $$
begin
  return query
  select
    documents.id,
    documents.content,
    documents.metadata,
    1 - (documents.embedding <=> query_embedding) as similarity
  from documents
  where documents.metadata @> filter
  order by documents.embedding <=> query_embedding
  limit match_count;
end;
$$;
