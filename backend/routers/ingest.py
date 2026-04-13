"""
PharmaOps Intelligence -- Ingest Router
POST /ingest - Upload documents for processing
GET /ingest/{job_id} - Check ingestion job status
"""
import uuid
import os
import aiofiles
from typing import List
from datetime import datetime
from fastapi import APIRouter, UploadFile, File, BackgroundTasks, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from models.database import get_db, Document, IngestJob
from models.schemas import IngestResponse, IngestJobStatus
from services.ingest_service import IngestService
from services.search_service import SearchService
from services.embedding_service import EmbeddingService

router = APIRouter(tags=["Ingestion"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


async def _process_files_background(job_id: str, file_paths: List[dict]):
    """Background task to process uploaded files."""
    from models.database import async_session

    search = SearchService()
    embeddings = EmbeddingService()
    ingest = IngestService(search_service=search, embedding_service=embeddings)

    async with async_session() as db:
        # Update job status
        job = await db.get(IngestJob, job_id)
        if job:
            job.status = "processing"
            job.started_at = datetime.utcnow()
            await db.commit()

        for i, file_info in enumerate(file_paths):
            try:
                result = await ingest.process_document(
                    file_path=file_info["path"],
                    filename=file_info["filename"],
                    doc_id=file_info["doc_id"],
                )

                # Update document record
                doc = await db.get(Document, file_info["doc_id"])
                if doc:
                    meta = result.get("metadata", {})
                    doc.status = result["status"]
                    doc.doc_type = meta.get("doc_type")
                    doc.batch_number = meta.get("batch_number")
                    doc.product_line = meta.get("product_line")
                    doc.severity = meta.get("severity")
                    doc.root_cause_category = meta.get("root_cause_category")
                    doc.chunk_count = result.get("chunks", 0)
                    doc.page_count = meta.get("page_count", 0)
                    doc.indexed_at = datetime.utcnow()
                    if result.get("errors"):
                        doc.error_message = "; ".join(result["errors"])

                # Update job progress
                if job:
                    job.processed_files = i + 1
                    job.progress_percent = ((i + 1) / len(file_paths)) * 100
                    job.current_step = f"Processed {file_info['filename']}"

                await db.commit()

            except Exception as e:
                logger.error(f"Background ingest error for {file_info['filename']}: {e}")
                if job:
                    job.failed_files = (job.failed_files or 0) + 1
                    job.error_log = (job.error_log or []) + [str(e)]
                    await db.commit()

        # Mark job complete
        if job:
            job.status = "complete" if (job.failed_files or 0) == 0 else "failed"
            job.completed_at = datetime.utcnow()
            await db.commit()

    logger.info(f"[INGEST] Job {job_id} complete: {len(file_paths)} files processed")


@router.post("/ingest", response_model=IngestResponse)
async def ingest_documents(
    files: List[UploadFile] = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: AsyncSession = Depends(get_db),
):
    """Upload one or more documents for ingestion into the knowledge base."""
    job_id = str(uuid.uuid4())
    file_paths = []

    # Create ingest job
    job = IngestJob(
        id=job_id,
        status="queued",
        total_files=len(files),
    )
    db.add(job)

    for file in files:
        doc_id = str(uuid.uuid4())

        # Save file to disk
        file_ext = os.path.splitext(file.filename)[1] if file.filename else ".pdf"
        save_path = os.path.join(UPLOAD_DIR, f"{doc_id}{file_ext}")

        async with aiofiles.open(save_path, "wb") as f:
            content = await file.read()
            await f.write(content)

        # Create document record
        doc = Document(
            id=doc_id,
            filename=file.filename or "unknown",
            original_path=save_path,
            file_size=len(content),
            mime_type=file.content_type,
            status="queued",
        )
        db.add(doc)

        file_paths.append({
            "path": save_path,
            "filename": file.filename or "unknown",
            "doc_id": doc_id,
        })

    await db.commit()

    # Start background processing
    background_tasks.add_task(_process_files_background, job_id, file_paths)

    return IngestResponse(
        job_id=job_id,
        status="queued",
        message=f"Queued {len(files)} file(s) for ingestion",
        total_files=len(files),
    )


@router.get("/ingest/{job_id}", response_model=IngestJobStatus)
async def get_ingest_status(
    job_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Check the status of an ingestion job."""
    job = await db.get(IngestJob, job_id)
    if not job:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Ingest job not found")

    return IngestJobStatus(
        job_id=job.id,
        status=job.status,
        total_files=job.total_files or 0,
        processed_files=job.processed_files or 0,
        failed_files=job.failed_files or 0,
        current_step=job.current_step,
        progress_percent=job.progress_percent or 0.0,
        error_log=job.error_log or [],
        created_at=job.created_at,
        completed_at=job.completed_at,
    )
