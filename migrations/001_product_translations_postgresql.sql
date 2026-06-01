-- PostgreSQL migration for multilingual product data.
-- Target: PostgreSQL 18.x compatible SQL.
--
-- Notes:
-- - PostgreSQL stores text as UTF-8 when the database encoding is UTF8.
-- - For large production tables, create indexes CONCURRENTLY outside a transaction.
-- - If the original product data currently lives in MySQL, migrate the base table
--   with pgloader, Debezium, dump/restore ETL, or an application-level data copy.

ALTER TABLE shop_products_1001_test
    ALTER COLUMN id SET NOT NULL,
    ALTER COLUMN shop_id SET NOT NULL,
    ALTER COLUMN product_id SET NOT NULL;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'pk_shop_products_1001_test'
    ) THEN
        ALTER TABLE shop_products_1001_test
            ADD CONSTRAINT pk_shop_products_1001_test PRIMARY KEY (id);
    END IF;
END;
$$;

CREATE UNIQUE INDEX IF NOT EXISTS uq_shop_product
    ON shop_products_1001_test (shop_id, product_id);

CREATE INDEX IF NOT EXISTS ix_shop_deleted_id
    ON shop_products_1001_test (shop_id, is_deleted, id);

CREATE INDEX IF NOT EXISTS ix_product_id
    ON shop_products_1001_test (product_id);

CREATE TABLE IF NOT EXISTS supported_languages (
    code VARCHAR(16) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_supported_languages_active
    ON supported_languages (is_active);

INSERT INTO supported_languages (code, name, is_active)
VALUES ('en', 'English', TRUE)
ON CONFLICT (code) DO UPDATE
SET name = EXCLUDED.name,
    is_active = EXCLUDED.is_active;

CREATE TABLE IF NOT EXISTS product_translations (
    id BIGSERIAL PRIMARY KEY,
    shop_id INTEGER NOT NULL,
    product_id BIGINT NOT NULL,
    language_code VARCHAR(16) NOT NULL REFERENCES supported_languages (code),
    title TEXT NOT NULL,
    meta_title TEXT NULL,
    handle TEXT NOT NULL,
    brand VARCHAR(255) NOT NULL,
    gender VARCHAR(30) NOT NULL,
    age_group VARCHAR(30) NOT NULL,
    tags TEXT NULL,
    google_product_category TEXT NOT NULL,
    source VARCHAR(30) NOT NULL DEFAULT 'source_copy',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_product_translation_language UNIQUE (shop_id, product_id, language_code)
);

CREATE INDEX IF NOT EXISTS ix_product_translations_language_shop
    ON product_translations (language_code, shop_id);

CREATE INDEX IF NOT EXISTS ix_product_translations_product_lookup
    ON product_translations (shop_id, product_id, language_code);

CREATE TABLE IF NOT EXISTS product_translation_migration_jobs (
    id BIGSERIAL PRIMARY KEY,
    status VARCHAR(30) NOT NULL DEFAULT 'queued',
    target_language_code VARCHAR(16) NULL,
    total_products INTEGER NOT NULL DEFAULT 0,
    processed_products INTEGER NOT NULL DEFAULT 0,
    failed_products INTEGER NOT NULL DEFAULT 0,
    last_processed_id INTEGER NOT NULL DEFAULT 0,
    error_message TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    started_at TIMESTAMPTZ NULL,
    completed_at TIMESTAMPTZ NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_migration_jobs_status_created
    ON product_translation_migration_jobs (status, created_at);

CREATE INDEX IF NOT EXISTS ix_migration_jobs_target_language
    ON product_translation_migration_jobs (target_language_code);

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_product_translations_updated_at ON product_translations;
CREATE TRIGGER trg_product_translations_updated_at
BEFORE UPDATE ON product_translations
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_product_translation_migration_jobs_updated_at ON product_translation_migration_jobs;
CREATE TRIGGER trg_product_translation_migration_jobs_updated_at
BEFORE UPDATE ON product_translation_migration_jobs
FOR EACH ROW EXECUTE FUNCTION set_updated_at();
