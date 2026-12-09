"""FastAPI entry point for PDFtool."""

from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import CORS_ORIGINS, OUTPUT_DIR, UPLOAD_DIR
from app.routers import convert, features, health
from app.services.cleanup import cleanup_old_files


@asynccontextmanager
async def lifespan(_app: FastAPI):
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    cleanup_old_files()
    yield


app = FastAPI(
    title="PDFtool API",
    version="2.0.0",
    description="Universal document conversion and PDF manipulation API.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api/v1", tags=["Health"])
app.include_router(convert.router, prefix="/api/v1", tags=["Conversion"])
app.include_router(features.router, prefix="/api/v1", tags=["Power Features"])


@app.get("/")
async def root():
    return {"message": "PDFtool API is running. Visit /docs for documentation."}
