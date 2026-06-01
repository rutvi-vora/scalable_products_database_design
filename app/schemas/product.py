from pydantic import BaseModel


class ProductRead(BaseModel):
    shop_id: int
    product_id: int
    language_code: str
    title: str
    meta_title: str | None
    handle: str
    brand: str
    gender: str
    age_group: str
    tags: str | None
    google_product_category: str


class ProductListResponse(BaseModel):
    items: list[ProductRead]
    limit: int
    offset: int
