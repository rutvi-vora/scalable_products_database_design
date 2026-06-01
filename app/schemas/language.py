from pydantic import BaseModel, Field


class LanguageCreate(BaseModel):
    code: str = Field(min_length=2, max_length=16, pattern=r"^[a-z]{2,3}(-[A-Z]{2})?$")
    name: str = Field(min_length=1, max_length=100)
    is_active: bool = True


class LanguageRead(LanguageCreate):
    class Config:
        from_attributes = True
