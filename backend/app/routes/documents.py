"""
Document manager endpoints, used by the React "Document Manager" screen:
GET list what's ingested, POST upload a new file, DELETE remove one.
"""

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.ingestion import SUPPORTED_EXTENSIONS, ingest_file_bytes
from app.vectorstore import delete_document, list_ingested_files

router = APIRouter()


class DocumentInfo(BaseModel):
    source: str
    chunk_count: int
    ingested_at: str


class UploadResult(BaseModel):
    status: str
    source: str
    chunk_count: int


@router.get("/api/documents", response_model=list[DocumentInfo])
def get_documents() -> list[dict]:
    return list_ingested_files()


@router.post("/api/documents", response_model=UploadResult)
async def upload_document(file: UploadFile = File(...)) -> UploadResult:
    extension = Path(file.filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{extension}'. Allowed: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
        )

    file_bytes = await file.read()
    result = ingest_file_bytes(file.filename, file_bytes)
    return UploadResult(**result)


@router.delete("/api/documents/{source}")
def remove_document(source: str) -> dict:
    delete_document(source)
    return {"status": "deleted", "source": source}
