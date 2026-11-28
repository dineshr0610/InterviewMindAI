-- InterviewMind AI: pgvector migration for local Ollama embeddings
-- =================================================================
-- NON-DESTRUCTIVE. The legacy Gemini column `embedding VECTOR(1536)` and its
-- index/functions are left untouched so the migration can be rolled back.
-- Gemini and Ollama vectors live in separate columns and are never compared.
--
-- Default model: qwen3-embedding:0.6b  ->  1024 dimensions
-- If you configure a different OLLAMA_EMBEDDING_MODEL, change 1024 below to
-- that model's dimension BEFORE running, and set OLLAMA_EMBEDDING_DIMENSIONS.
--
-- Run in the Supabase SQL editor (or psql), then backfill with:
--   python scripts/backfill_ollama_embeddings.py --apply

CREATE EXTENSION IF NOT EXISTS vector;

-- Fresh projects: create the table if it does not exist yet.
CREATE TABLE IF NOT EXISTS public.document_embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    content TEXT NOT NULL,
    metadata JSONB DEFAULT '{}'::jsonb,
    embedding VECTOR(1536),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE public.document_embeddings
    ADD COLUMN IF NOT EXISTS embedding_ollama VECTOR(1024);

-- HNSW works well for a few thousand rows and needs no training step (unlike IVFFlat).
CREATE INDEX IF NOT EXISTS document_embeddings_ollama_hnsw_idx
    ON public.document_embeddings
    USING hnsw (embedding_ollama vector_cosine_ops);

CREATE INDEX IF NOT EXISTS document_embeddings_metadata_gin_idx
    ON public.document_embeddings USING gin (metadata jsonb_path_ops);

CREATE OR REPLACE FUNCTION public.match_document_embeddings_ollama(
    query_embedding VECTOR(1024),
    metadata_filter JSONB DEFAULT '{}'::jsonb,
    match_threshold FLOAT DEFAULT 0.55,
    match_count INT DEFAULT 8
)
RETURNS TABLE (id UUID, content TEXT, metadata JSONB, similarity FLOAT)
LANGUAGE SQL
STABLE
AS $$
    SELECT de.id,
           de.content,
           de.metadata,
           1 - (de.embedding_ollama <=> query_embedding) AS similarity
    FROM public.document_embeddings de
    WHERE de.embedding_ollama IS NOT NULL
      AND de.metadata @> metadata_filter
      AND (de.metadata->>'status' IS NULL OR de.metadata->>'status' != 'inactive')
      AND 1 - (de.embedding_ollama <=> query_embedding) >= match_threshold
    ORDER BY de.embedding_ollama <=> query_embedding
    LIMIT match_count;
$$;

-- Rollback (only if you want to remove the Ollama vectors):
--   DROP FUNCTION IF EXISTS public.match_document_embeddings_ollama(VECTOR(1024), JSONB, FLOAT, INT);
--   DROP INDEX IF EXISTS public.document_embeddings_ollama_hnsw_idx;
--   ALTER TABLE public.document_embeddings DROP COLUMN IF EXISTS embedding_ollama;
