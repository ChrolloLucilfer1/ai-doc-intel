from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.logging_config import logger
from app.db.database import get_db
from app.db.models import Document, User
from app.schemas.document import DocumentOut
from app.services import vector_store
from app.services.document_processor import chunk_text, extract_text
from app.services.rag import ingest_document

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_EXTENSIONS = (".pdf", ".txt", ".md")


@router.post("/upload", response_model=DocumentOut)
async def upload_document(
    file: UploadFile,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not file.filename.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=400, detail=f"Only {ALLOWED_EXTENSIONS} files are supported"
        )

    raw_bytes = await file.read()
    document = Document(owner_id=current_user.id, filename=file.filename, status="processing")
    db.add(document)
    db.commit()
    db.refresh(document)

    try:
        text = extract_text(file.filename, raw_bytes)
        chunks = chunk_text(text)
        if not chunks:
            raise ValueError("No extractable text found in document")

        chunk_count = ingest_document(document.id, current_user.id, file.filename, chunks)
        document.status = "ready"
        document.chunk_count = chunk_count
    except Exception as exc:  # noqa: BLE001 - surface failure on the document record
        logger.exception("Failed to ingest document %s: %s", document.id, exc)
        document.status = "failed"

    db.commit()
    db.refresh(document)
    return document


@router.get("", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Document).filter(Document.owner_id == current_user.id).all()


@router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    document = db.get(Document, document_id)
    if not document or document.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Document not found")

    vector_store.delete_document(document_id)
    db.delete(document)
    db.commit()
