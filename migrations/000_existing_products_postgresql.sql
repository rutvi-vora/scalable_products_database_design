-- PostgreSQL version of the existing product table.
-- Use this only when creating the schema fresh in PostgreSQL. If the table has
-- already been migrated from MySQL, apply 001_product_translations_postgresql.sql.

CREATE TABLE IF NOT EXISTS shop_products_1001_test (
    id INTEGER NOT NULL,
    shop_id INTEGER NOT NULL,
    product_id BIGINT NOT NULL,
    title TEXT NOT NULL,
    variants_count INTEGER NOT NULL DEFAULT 0,
    meta_title TEXT NULL,
    handle TEXT NOT NULL,
    brand VARCHAR(255) NOT NULL,
    gender VARCHAR(30) NOT NULL,
    age_group VARCHAR(30) NOT NULL,
    tags TEXT NULL,
    google_product_category TEXT NOT NULL,
    google_status SMALLINT NOT NULL DEFAULT 0,
    is_available_for_google SMALLINT NOT NULL DEFAULT 1,
    is_available_for_google_display_ads SMALLINT NOT NULL DEFAULT 1,
    is_available_for_google_shopping_actions SMALLINT NOT NULL DEFAULT 1,
    is_available_for_bing SMALLINT NOT NULL DEFAULT 1,
    is_available_for_facebook SMALLINT NOT NULL DEFAULT 1,
    is_available_for_xml SMALLINT NOT NULL DEFAULT 1,
    is_deleted SMALLINT NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NULL DEFAULT now()
);
