-- Optional direct SQL backfill for English only.
-- Prefer the Celery migration for production because it throttles writes in batches.

INSERT INTO product_translations (
    shop_id,
    product_id,
    language_code,
    title,
    meta_title,
    handle,
    brand,
    gender,
    age_group,
    tags,
    google_product_category,
    source
)
SELECT
    shop_id,
    product_id,
    'en',
    title,
    meta_title,
    handle,
    brand,
    gender,
    age_group,
    tags,
    google_product_category,
    'source_copy'
FROM shop_products_1001_test
WHERE is_deleted = 0
ON CONFLICT ON CONSTRAINT uq_product_translation_language DO UPDATE
SET title = EXCLUDED.title,
    meta_title = EXCLUDED.meta_title,
    handle = EXCLUDED.handle,
    brand = EXCLUDED.brand,
    gender = EXCLUDED.gender,
    age_group = EXCLUDED.age_group,
    tags = EXCLUDED.tags,
    google_product_category = EXCLUDED.google_product_category,
    source = EXCLUDED.source,
    updated_at = now();
