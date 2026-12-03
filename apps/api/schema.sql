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

CREATE TABLE IF NOT EXISTS obsidian_private.candles (
    product text NOT NULL CHECK (product IN ('BTC-USD','ETH-USD','SOL-USD')),
    started_at timestamptz NOT NULL,
    opening double precision NOT NULL CHECK (opening > 0),
    high double precision NOT NULL,
    low double precision NOT NULL CHECK (low > 0),
    closing double precision NOT NULL CHECK (closing > 0),
    volume double precision NOT NULL CHECK (volume >= 0),
    PRIMARY KEY (product,started_at),
    CHECK (low <= opening AND opening <= high AND low <= closing AND closing <= high)
);
ALTER TABLE obsidian_private.candles ENABLE ROW LEVEL SECURITY;
