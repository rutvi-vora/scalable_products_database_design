from sqlalchemy import BigInteger, DateTime, Integer, SmallInteger, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Product(Base):
    __tablename__ = "shop_products_1001_test"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    shop_id: Mapped[int] = mapped_column(Integer, nullable=False)
    product_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    variants_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    meta_title: Mapped[str | None] = mapped_column(Text)
    handle: Mapped[str] = mapped_column(Text, nullable=False)
    brand: Mapped[str] = mapped_column(String(255), nullable=False)
    gender: Mapped[str] = mapped_column(String(30), nullable=False)
    age_group: Mapped[str] = mapped_column(String(30), nullable=False)
    tags: Mapped[str | None] = mapped_column(Text)
    google_product_category: Mapped[str] = mapped_column(Text, nullable=False)
    google_status: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    is_available_for_google: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    is_available_for_google_display_ads: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    is_available_for_google_shopping_actions: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    is_available_for_bing: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    is_available_for_facebook: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    is_available_for_xml: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    is_deleted: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    created_at: Mapped[object | None] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[object | None] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
