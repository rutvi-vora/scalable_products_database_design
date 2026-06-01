from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.language import Language
from app.models.migration_job import MigrationJob
from app.models.product import Product
from app.models.product_translation import ProductTranslation


TRANSLATABLE_PRODUCT_FIELDS = (
    "title",
    "meta_title",
    "handle",
    "brand",
    "gender",
    "age_group",
    "tags",
    "google_product_category",
)


def create_migration_job(db: Session, target_language_code: str | None) -> MigrationJob:
    if target_language_code is not None and db.get(Language, target_language_code) is None:
        raise ValueError(f"Unsupported language: {target_language_code}")

    total_products = db.scalar(select(func.count()).select_from(Product).where(Product.is_deleted == 0)) or 0
    job = MigrationJob(
        status="queued",
        target_language_code=target_language_code,
        total_products=total_products,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def mark_job_started(db: Session, job_id: int) -> None:
    db.execute(
        update(MigrationJob)
        .where(MigrationJob.id == job_id, MigrationJob.status == "queued")
        .values(status="running", started_at=datetime.utcnow())
    )
    db.commit()


def mark_job_failed(db: Session, job_id: int, error_message: str) -> None:
    db.execute(
        update(MigrationJob)
        .where(MigrationJob.id == job_id)
        .values(status="failed", error_message=error_message[:65535], completed_at=datetime.utcnow())
    )
    db.commit()


def mark_job_completed(db: Session, job_id: int) -> None:
    db.execute(
        update(MigrationJob)
        .where(MigrationJob.id == job_id)
        .values(status="completed", completed_at=datetime.utcnow())
    )
    db.commit()


def get_target_languages(db: Session, job: MigrationJob) -> list[str]:
    if job.target_language_code:
        return [job.target_language_code]
    return list(db.scalars(select(Language.code).where(Language.is_active.is_(True)).order_by(Language.code)))


def migrate_next_batch(db: Session, job_id: int, batch_size: int | None = None) -> tuple[int, int, bool]:
    job = db.get(MigrationJob, job_id)
    if job is None:
        raise ValueError(f"Migration job {job_id} not found")
    if job.status not in {"queued", "running"}:
        return 0, job.last_processed_id, False

    limit = batch_size or get_settings().migration_batch_size
    languages = get_target_languages(db, job)
    if not languages:
        mark_job_completed(db, job_id)
        return 0, job.last_processed_id, False

    products = list(
        db.scalars(
            select(Product)
            .where(Product.is_deleted == 0, Product.id > job.last_processed_id)
            .order_by(Product.id)
            .limit(limit)
        )
    )
    if not products:
        mark_job_completed(db, job_id)
        return 0, job.last_processed_id, False

    rows = []
    for product in products:
        for language_code in languages:
            rows.append(
                {
                    "shop_id": product.shop_id,
                    "product_id": product.product_id,
                    "language_code": language_code,
                    "title": product.title,
                    "meta_title": product.meta_title,
                    "handle": product.handle,
                    "brand": product.brand,
                    "gender": product.gender,
                    "age_group": product.age_group,
                    "tags": product.tags,
                    "google_product_category": product.google_product_category,
                    "source": "source_copy",
                }
            )

    stmt = postgresql_insert(ProductTranslation).values(rows)
    update_columns = {
        field: getattr(stmt.excluded, field)
        for field in (*TRANSLATABLE_PRODUCT_FIELDS, "source")
    }
    update_columns["updated_at"] = func.now()
    db.execute(
        stmt.on_conflict_do_update(
            constraint="uq_product_translation_language",
            set_=update_columns,
        )
    )

    last_processed_id = products[-1].id
    processed = len(products)
    db.execute(
        update(MigrationJob)
        .where(MigrationJob.id == job_id)
        .values(
            status="running",
            processed_products=MigrationJob.processed_products + processed,
            last_processed_id=last_processed_id,
        )
    )
    db.commit()

    has_more = processed == limit
    if not has_more:
        db.execute(
            update(MigrationJob)
            .where(MigrationJob.id == job_id)
            .values(status="completed", completed_at=datetime.utcnow())
        )
        db.commit()

    return processed, last_processed_id, has_more
