from fastapi import FastAPI

from app.api.routes import router

app = FastAPI(
    title="Product Translation Service",
    version="1.0.0",
    description="Scalable product translation storage and asynchronous migration APIs.",
)

app.include_router(router, prefix="/api/v1")
