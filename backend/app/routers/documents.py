import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException

from backend.app.config import settings
from backend.app.models import DocumentUploadResponse, DocumentInfo
from backend.app.services import extractor, chunker, embedder, elastic

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(400, "No filename provided")

    suffix = Path(file.filename).suffix.lower()
    if suffix not in (".pdf", ".doc", ".docx"):
        raise HTTPException(400, "PDF 또는 DOC/DOCX 파일만 지원됩니다")

    document_id = str(uuid.uuid4())

    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    save_path = settings.upload_dir / f"{document_id}{suffix}"

    content = await file.read()
    save_path.write_bytes(content)

    try:
        text = extractor.extract_text(save_path)

        if not text.strip():
            raise HTTPException(400, "문서에서 텍스트를 추출할 수 없습니다")

        chunks = chunker.chunk_legal_document(
            text=text,
            document_id=document_id,
            max_length=settings.chunk_max_length,
            overlap=settings.chunk_overlap,
        )

        texts = [c.content for c in chunks]
        embeddings = embedder.embed_texts(texts)

        elastic.ensure_index()
        elastic.index_chunks(chunks, embeddings, file.filename)

        return DocumentUploadResponse(
            document_id=document_id,
            filename=file.filename,
            total_chunks=len(chunks),
            status="indexed",
        )
    except HTTPException:
        raise
    except Exception as e:
        save_path.unlink(missing_ok=True)
        raise HTTPException(500, f"문서 처리 중 오류가 발생했습니다: {e}")


@router.get("/", response_model=list[DocumentInfo])
async def list_documents():
    try:
        return elastic.list_documents()
    except Exception:
        return []


@router.delete("/{document_id}")
async def delete_document(document_id: str):
    elastic.delete_document(document_id)

    for f in settings.upload_dir.glob(f"{document_id}.*"):
        f.unlink(missing_ok=True)

    return {"status": "deleted", "document_id": document_id}
