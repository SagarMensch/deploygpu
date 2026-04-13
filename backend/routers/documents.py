"""
PharmaOps Intelligence -- Documents Router
GET /documents - List all documents
DELETE /documents/{doc_id} - Remove a document
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from models.database import get_db, Document
from models.schemas import DocumentInfo, DocumentListResponse
from services.search_service import SearchService

router = APIRouter(tags=["Documents"])


@router.get("/documents", response_model=DocumentListResponse)
async def list_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    doc_type: Optional[str] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """List all indexed documents with pagination and filtering."""
    query = select(Document).order_by(desc(Document.created_at))

    if doc_type:
        query = query.where(Document.doc_type == doc_type)
    if status:
        query = query.where(Document.status == status)

    # Count total
    count_query = select(func.count()).select_from(Document)
    if doc_type:
        count_query = count_query.where(Document.doc_type == doc_type)
    if status:
        count_query = count_query.where(Document.status == status)
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Paginate
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    documents = result.scalars().all()

    return DocumentListResponse(
        documents=[
            DocumentInfo(
                id=doc.id,
                filename=doc.filename,
                doc_type=doc.doc_type,
                status=doc.status,
                page_count=doc.page_count,
                chunk_count=doc.chunk_count,
                batch_number=doc.batch_number,
                product_line=doc.product_line,
                severity=doc.severity,
                event_date=doc.event_date,
                created_at=doc.created_at,
                file_size=doc.file_size,
            )
            for doc in documents
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.delete("/documents/{doc_id}")
async def delete_document(
    doc_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Remove a document and all its chunks from the index."""
    doc = await db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Delete from OpenSearch
    search = SearchService()
    deleted_chunks = await search.delete_document_chunks(doc_id)

    # Delete from database
    await db.delete(doc)
    await db.commit()

    logger.info(f"Deleted document {doc_id} ({doc.filename}), {deleted_chunks} chunks removed")

    return {
        "message": f"Document '{doc.filename}' deleted successfully",
        "doc_id": doc_id,
        "chunks_removed": deleted_chunks,
    }
