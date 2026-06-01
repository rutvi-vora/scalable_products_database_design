from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.migration_job import MigrationJob
from app.schemas.language import LanguageCreate, LanguageRead
from app.schemas.migration import MigrationProgressResponse, MigrationStartRequest, MigrationStartResponse
from app.schemas.product import ProductListResponse
from app.services.language_service import list_languages, upsert_language
from app.services.migration_service import create_migration_job
from app.services.product_service import list_products
from app.workers.tasks import run_translation_migration

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/languages", response_model=list[LanguageRead])
def get_languages(db: Session = Depends(get_db)) -> list[LanguageRead]:
    return list_languages(db)


@router.post("/languages", response_model=LanguageRead, status_code=status.HTTP_201_CREATED)
def create_or_update_language(payload: LanguageCreate, db: Session = Depends(get_db)) -> LanguageRead:
    return upsert_language(db, payload)


@router.get("/shops/{shop_id}/products", response_model=ProductListResponse)
def get_products(
    shop_id: int,
    language_code: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> ProductListResponse:
    items = list_products(db, shop_id=shop_id, language_code=language_code, limit=limit, offset=offset)
    return ProductListResponse(items=items, limit=limit, offset=offset)


@router.post("/migrations/product-translations", response_model=MigrationStartResponse, status_code=status.HTTP_202_ACCEPTED)
def start_product_translation_migration(
    payload: MigrationStartRequest,
    db: Session = Depends(get_db),
) -> MigrationStartResponse:
    try:
        job = create_migration_job(db, payload.target_language_code)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    run_translation_migration.delay(job.id, payload.batch_size)
    return MigrationStartResponse(job_id=job.id, status=job.status)


@router.get("/migrations/product-translations/{job_id}", response_model=MigrationProgressResponse)
def get_product_translation_migration(job_id: int, db: Session = Depends(get_db)) -> MigrationProgressResponse:
    job = db.get(MigrationJob, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Migration job not found")

    progress_percent = 100.0 if job.total_products == 0 else round((job.processed_products / job.total_products) * 100, 2)
    return MigrationProgressResponse(
        job_id=job.id,
        status=job.status,
        target_language_code=job.target_language_code,
        total_products=job.total_products,
        processed_products=job.processed_products,
        failed_products=job.failed_products,
        last_processed_id=job.last_processed_id,
        progress_percent=min(progress_percent, 100.0),
        error_message=job.error_message,
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
    )
