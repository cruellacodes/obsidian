CREATE SCHEMA IF NOT EXISTS obsidian_private;
REVOKE ALL ON SCHEMA obsidian_private FROM PUBLIC;
CREATE TABLE IF NOT EXISTS obsidian_private.research (
    source text NOT NULL,
    external_id text NOT NULL,
    title text NOT NULL,
    published_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL,
    payload jsonb NOT NULL,
    first_seen_at timestamptz NOT NULL DEFAULT now(),
    last_seen_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (source, external_id)
);
CREATE INDEX IF NOT EXISTS research_published_idx ON obsidian_private.research (published_at DESC, external_id);
CREATE TABLE IF NOT EXISTS obsidian_private.ingestion_runs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source text NOT NULL,
    finished_at timestamptz NOT NULL DEFAULT now(),
    status text NOT NULL CHECK (status IN ('success','failure')),
    item_count integer NOT NULL CHECK (item_count >= 0)
);
CREATE INDEX IF NOT EXISTS ingestion_runs_source_idx ON obsidian_private.ingestion_runs (source, finished_at DESC);
ALTER TABLE obsidian_private.research ENABLE ROW LEVEL SECURITY;
ALTER TABLE obsidian_private.ingestion_runs ENABLE ROW LEVEL SECURITY;
