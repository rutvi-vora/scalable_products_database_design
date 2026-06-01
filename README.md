# Product Translation Service

FastAPI service for storing product information in any number of languages without future schema changes. The design keeps the existing product table as the canonical source for non-localized product/channel state and stores localized product fields in a separate translation table keyed by `(shop_id, product_id, language_code)`.

## Architecture Decisions

### 1. Do not add language columns

Avoid schemas like `title_en`, `title_fr`, or per-language product tables. They require DDL every time a language is added and become painful to index, query, and migrate.

This service uses:

- `supported_languages`: one row per language, for example `en`, `fr`, `hi`, `en-US`.
- `product_translations`: one row per product per language.
- `product_translation_migration_jobs`: progress and status for asynchronous backfills.

Adding a language is now data-only:

```sql
INSERT INTO supported_languages (code, name) VALUES ('fr', 'French');
```

Then start a migration job for that language through the API.

### 2. Existing product table remains canonical

`shop_products_1001_test` continues to hold product identity, availability flags, deletion status, timestamps, and other non-localized operational data. The translation table only stores fields that can vary by language:

- `title`
- `meta_title`
- `handle`
- `brand`
- `gender`
- `age_group`
- `tags`
- `google_product_category`

This keeps updates scoped and avoids duplicating channel flags for every language.

### 3. PostgreSQL and UTF-8 everywhere

The original MySQL table used `latin1`, which cannot safely support many languages. PostgreSQL databases should be created with `UTF8` encoding, which supports multilingual content without per-table charset settings.

If the current data is still in MySQL, move it to PostgreSQL using a controlled ETL path such as `pgloader`, Debezium, dump/restore transformation, or an application-level migration. For very large production tables, create indexes with `CONCURRENTLY` during a low-traffic window.

## API

Base path: `/api/v1`

### Health

```http
GET /api/v1/health
```

### Languages

```http
GET /api/v1/languages
POST /api/v1/languages
```

Example:

```json
{
  "code": "fr",
  "name": "French",
  "is_active": true
}
```

### Products With Translation Fallback

```http
GET /api/v1/shops/{shop_id}/products?language_code=fr&limit=100&offset=0
```

The query left-joins `product_translations`. If a requested translation is missing, it falls back to the source product table.

### Start Migration

```http
POST /api/v1/migrations/product-translations
```

Body:

```json
{
  "target_language_code": "fr",
  "batch_size": 1000
}
```

If `target_language_code` is omitted, the job migrates all active supported languages.

### Track Migration Progress

```http
GET /api/v1/migrations/product-translations/{job_id}
```

Response includes:

- `status`: `queued`, `running`, `completed`, or `failed`
- `total_products`
- `processed_products`
- `failed_products`
- `last_processed_id`
- `progress_percent`
- timestamps and error details

## Migration Strategy

1. If creating the product table fresh, apply `migrations/000_existing_products_postgresql.sql`.
2. Apply `migrations/001_product_translations_postgresql.sql`.
3. Add supported languages through `/languages` or SQL.
4. Start a migration job through `/migrations/product-translations`.
5. Celery processes products in ID-ordered batches.
6. Each batch uses PostgreSQL `INSERT ... ON CONFLICT DO UPDATE` for idempotency.
7. The job record is updated after every batch.

The backfill copies the existing English source values into each target language as `source_copy`. In a real translation pipeline, replace this copy step with a translator/provider call and keep `source` values such as `machine_translation`, `human_translation`, or `source_copy`.

## Performance Strategy

### Indexes

The migration adds:

- `shop_products_1001_test`: `(shop_id, product_id)` unique lookup
- `shop_products_1001_test`: `(shop_id, is_deleted, id)` for product listing and batch reads
- `product_translations`: unique `(shop_id, product_id, language_code)`
- `product_translations`: `(language_code, shop_id)` for language-scoped reads
- `product_translation_migration_jobs`: `(status, created_at)` for job monitoring

### Query Shape

Product reads use a single left join:

```sql
SELECT ...
FROM shop_products_1001_test p
LEFT JOIN product_translations t
  ON t.shop_id = p.shop_id
 AND t.product_id = p.product_id
 AND t.language_code = ?
WHERE p.shop_id = ?
  AND p.is_deleted = 0
ORDER BY p.id
LIMIT ? OFFSET ?;
```

For very deep pagination, replace `OFFSET` with cursor pagination using `id > last_seen_id`.

### Batch Processing

Celery is configured with:

- `worker_prefetch_multiplier=1`
- `task_acks_late=True`
- Redis broker/backend
- idempotent batch writes

Recommended initial batch size: `1000`. Increase only after observing DB write latency, lock waits, Redis queue depth, and replica lag.

### Scalability Notes

- Partition or shard by `shop_id` if product volume grows beyond a single database node.
- Keep translation rows normalized. Do not store language JSON blobs if you need efficient language-specific filtering, uniqueness, or partial updates.
- Use read replicas for product feed reads if migration writes compete with customer traffic.
- Use `CREATE INDEX CONCURRENTLY` for new indexes on very large PostgreSQL tables.
- Store only localized fields in `product_translations`; do not multiply operational flags by language unless the business rule truly differs per locale.

## Local Setup

Create `.env` from `.env.example`, then install dependencies:

```bash
pip install -r requirements.txt
```

Run the API:

```bash
uvicorn app.main:app --reload
```

Run the worker:

```bash
celery -A app.workers.celery_app.celery_app worker --loglevel=info
```

Apply SQL manually against PostgreSQL:

```bash
psql postgresql://user:password@127.0.0.1:5432/products_db -f migrations/001_product_translations_postgresql.sql
```

### Troubleshooting Database URLs

If you see:

```text
psycopg.OperationalError: [Errno -2] Name or service not known
```

check `DATABASE_URL`. This usually means the hostname cannot be resolved, or the password contains special URL characters that were not percent-encoded.

For example, if the password is `abc@108`, do not write:

```env
DATABASE_URL=postgresql+psycopg://postgres:abc@108@127.0.0.1:5432/products_db
```

Write:

```env
DATABASE_URL=postgresql+psycopg://postgres:abc%40108@127.0.0.1:5432/products_db
```

Common encodings:

- `@` becomes `%40`
- `#` becomes `%23`
- `/` becomes `%2F`
- `:` becomes `%3A`
- space becomes `%20`

## Assumptions

- PostgreSQL 18.3 compatible database.
- Database encoding is `UTF8`.
- `id` is stable and monotonically increasing enough for batch pagination.
- Existing product content is English and should be copied into target languages as an initial placeholder.
- Real translation generation can be added inside `migrate_next_batch` without changing the schema.
- Existing table name remains `shop_products_1001_test` for compatibility with the provided DDL.
