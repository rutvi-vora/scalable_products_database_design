from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.product import Product
from app.models.product_translation import ProductTranslation
from app.schemas.product import ProductRead


def list_products(db: Session, shop_id: int, language_code: str | None, limit: int, offset: int) -> list[ProductRead]:
    lang = language_code or get_settings().default_language_code

    stmt = (
        select(Product, ProductTranslation)
        .outerjoin(
            ProductTranslation,
            and_(
                ProductTranslation.shop_id == Product.shop_id,
                ProductTranslation.product_id == Product.product_id,
                ProductTranslation.language_code == lang,
            ),
        )
        .where(Product.shop_id == shop_id, Product.is_deleted == 0)
        .order_by(Product.id)
        .limit(limit)
        .offset(offset)
    )

    items: list[ProductRead] = []
    for product, translation in db.execute(stmt):
        source = translation or product
        items.append(
            ProductRead(
                shop_id=product.shop_id,
                product_id=product.product_id,
                language_code=lang if translation else get_settings().default_language_code,
                title=source.title,
                meta_title=source.meta_title,
                handle=source.handle,
                brand=source.brand,
                gender=source.gender,
                age_group=source.age_group,
                tags=source.tags,
                google_product_category=source.google_product_category,
            )
        )
    return items
