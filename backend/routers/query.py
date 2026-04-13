"""
PharmaOps Intelligence -- Query Router
POST /query - Submit natural language query with streaming response
"""
import uuid
import time
import json
from datetime import datetime
from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from models.database import get_db, QueryLog
from models.schemas import QueryRequest, QueryResponse, Citation
from services.llm_service import LLMService
from services.search_service import SearchService
from services.embedding_service import EmbeddingService

router = APIRouter(tags=["Query"])


@router.post("/query")
async def query_documents(
    request: QueryRequest,
    http_request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Submit a natural language query. Returns streaming LLM response with citations."""
    query_id = str(uuid.uuid4())
    start_time = time.time()

    search = SearchService()
    embeddings = EmbeddingService()
    llm = LLMService()

    # Step 1: Generate query embedding
    query_embedding = await embeddings.embed_query(request.query)

    # Step 2: Build filters
    filters = {}
    if request.doc_type:
        filters["doc_type"] = request.doc_type.value
    if request.product_line:
        filters["product_line"] = request.product_line
    if request.severity:
        filters["severity"] = request.severity.value

    # Step 3: Hybrid search
    results = await search.hybrid_search(
        query_text=request.query,
        query_embedding=query_embedding,
        filters=filters if filters else None,
        top_k=request.top_k * 4,  # Retrieve more for reranking
    )

    # Step 4: Build context from search results
    context_parts = []
    citations = []
    for i, hit in enumerate(results[:request.top_k]):
        context_parts.append(
            f"[Document {i+1}: {hit.get('filename', 'Unknown')}, "
            f"Page {hit.get('page_number', 'N/A')}, "
            f"Type: {hit.get('doc_type', 'N/A')}]\n"
            f"{hit.get('content', '')}\n"
        )
        citations.append({
            "document_name": hit.get("filename", "Unknown"),
            "doc_type": hit.get("doc_type", "unknown"),
            "page_number": hit.get("page_number"),
            "event_date": hit.get("event_date"),
            "relevance_score": round(hit.get("score", 0), 3),
            "content_preview": hit.get("content", "")[:200],
        })

    context = "\n---\n".join(context_parts)

    # Determine prompt type based on query content
    query_lower = request.query.lower()
    prompt_type = "deviation_qa"
    if any(kw in query_lower for kw in ["sop", "procedure", "protocol", "how to"]):
        prompt_type = "sop_qa"

    # Step 5: Stream LLM response
    async def generate_stream():
        full_response = []

        # Send citations first
        citations_data = json.dumps({"type": "citations", "data": citations})
        yield f"data: {citations_data}\n\n"

        # Stream LLM response
        generator = await llm.generate(
            prompt_type=prompt_type,
            user_message=request.query,
            context=context,
            stream=True,
        )

        async for token in generator:
            full_response.append(token)
            token_data = json.dumps({"type": "token", "data": token})
            yield f"data: {token_data}\n\n"

        # Send completion signal
        latency_ms = int((time.time() - start_time) * 1000)
        complete_data = json.dumps({
            "type": "complete",
            "data": {
                "query_id": query_id,
                "model_used": llm.settings.llm_model,
                "latency_ms": latency_ms,
            }
        })
        yield f"data: {complete_data}\n\n"

        # Log query for audit trail
        try:
            from models.database import async_session
            async with async_session() as log_db:
                log = QueryLog(
                    id=query_id,
                    query_text=request.query,
                    query_type=prompt_type,
                    filters_applied=filters if filters else None,
                    retrieved_doc_ids=[h.get("doc_id") for h in results[:request.top_k]],
                    response_text="".join(full_response),
                    model_used=llm.settings.llm_model,
                    latency_ms=latency_ms,
                    ip_address=http_request.client.host if http_request.client else None,
                )
                log_db.add(log)
                await log_db.commit()
        except Exception as e:
            logger.warning(f"Failed to log query: {e}")

    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Query-ID": query_id,
        },
    )
