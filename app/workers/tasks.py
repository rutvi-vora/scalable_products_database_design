from app.db.session import SessionLocal
from app.services.migration_service import mark_job_failed, mark_job_started, migrate_next_batch
from app.workers.celery_app import celery_app


@celery_app.task(name="product_translations.run_migration")
def run_translation_migration(job_id: int, batch_size: int | None = None) -> dict[str, int | bool]:
    db = SessionLocal()
    try:
        mark_job_started(db, job_id)
        processed, last_processed_id, has_more = migrate_next_batch(db, job_id, batch_size)
    except Exception as exc:
        mark_job_failed(db, job_id, str(exc))
        raise
    finally:
        db.close()

    if has_more:
        run_translation_migration.delay(job_id, batch_size)

    return {
        "processed": processed,
        "last_processed_id": last_processed_id,
        "has_more": has_more,
    }
