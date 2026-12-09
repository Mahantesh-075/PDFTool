"""Health check endpoint."""

from fastapi import APIRouter

from app.config import MAX_FILE_SIZE_MB, SUPPORTED_PATHWAYS

router = APIRouter()


@router.get("/health")
async def health_check():
    return {
        "status": "ok",
        "message": "PDFtool API is running",
        "version": "2.0.0",
        "supported_pathways": len(SUPPORTED_PATHWAYS),
        "max_file_size_mb": MAX_FILE_SIZE_MB,
    }
