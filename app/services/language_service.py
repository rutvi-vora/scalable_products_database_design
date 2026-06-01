from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.language import Language
from app.schemas.language import LanguageCreate


def list_languages(db: Session, active_only: bool = True) -> list[Language]:
    stmt = select(Language).order_by(Language.code)
    if active_only:
        stmt = stmt.where(Language.is_active.is_(True))
    return list(db.scalars(stmt))


def upsert_language(db: Session, payload: LanguageCreate) -> Language:
    language = db.get(Language, payload.code)
    if language is None:
        language = Language(code=payload.code, name=payload.name, is_active=payload.is_active)
        db.add(language)
    else:
        language.name = payload.name
        language.is_active = payload.is_active
    db.commit()
    db.refresh(language)
    return language
