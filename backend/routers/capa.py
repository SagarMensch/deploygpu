"""
PharmaOps Intelligence -- CAPA Router
POST /capa/draft - Generate structured CAPA from deviation description
"""
import uuid
import time
import json
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from models.database import get_db, CAPADraft
from models.schemas import CAPARequest, CAPAResponse
from services.llm_service import LLMService
from services.search_service import SearchService
from services.embedding_service import EmbeddingService

router = APIRouter(tags=["CAPA"])


@router.post("/capa/draft", response_model=CAPAResponse)
async def draft_capa(
    request: CAPARequest,
    db: AsyncSession = Depends(get_db),
):
    """Generate a structured CAPA draft from a deviation description."""
    capa_id = str(uuid.uuid4())
    start_time = time.time()

    search = SearchService()
    embeddings = EmbeddingService()
    llm = LLMService()

    # Step 1: Find similar historical deviations
    query_embedding = await embeddings.embed_query(request.deviation_description)
    similar = await search.hybrid_search(
        query_text=request.deviation_description,
        query_embedding=query_embedding,
        filters={"doc_type": "deviation"},
        top_k=10,
    )

    # Step 2: Find relevant SOPs
    sop_results = await search.hybrid_search(
        query_text=request.deviation_description,
        query_embedding=query_embedding,
        filters={"doc_type": "sop"},
        top_k=5,
    )

    # Step 3: Build context
    context_parts = ["SIMILAR HISTORICAL DEVIATIONS:"]
    similar_deviations = []
    for i, hit in enumerate(similar[:5]):
        context_parts.append(
            f"\n{i+1}. {hit.get('filename', 'Unknown')} "
            f"(Batch: {hit.get('batch_number', 'N/A')}, "
            f"Root Cause: {hit.get('root_cause_category', 'N/A')})\n"
            f"{hit.get('content', '')}"
        )
        similar_deviations.append({
            "doc_id": hit.get("doc_id"),
            "filename": hit.get("filename"),
            "batch_number": hit.get("batch_number"),
            "root_cause": hit.get("root_cause_category"),
            "severity": hit.get("severity"),
        })

    context_parts.append("\n\nRELEVANT SOPs:")
    sops_referenced = []
    for hit in sop_results[:3]:
        context_parts.append(
            f"\n- {hit.get('filename', 'Unknown')}: {hit.get('content', '')[:300]}"
        )
        sops_referenced.append(hit.get("filename", "Unknown"))

    context = "\n".join(context_parts)

    # Step 4: Generate CAPA
    user_message = (
        f"Generate a CAPA for the following deviation:\n\n"
        f"Deviation Description: {request.deviation_description}\n"
    )
    if request.batch_number:
        user_message += f"Batch Number: {request.batch_number}\n"
    if request.product_line:
        user_message += f"Product Line: {request.product_line}\n"

    raw_response = await llm.generate(
        prompt_type="capa_draft",
        user_message=user_message,
        context=context,
        stream=False,
    )

    # Step 5: Parse LLM response
    try:
        capa_data = json.loads(raw_response)
    except json.JSONDecodeError:
        # If LLM did not return valid JSON, create structured response from text
        capa_data = {
            "deviation_summary": raw_response[:500],
            "immediate_containment": "See generated text above",
            "root_cause_why1": "",
            "root_cause_why2": "",
            "root_cause_why3": "",
            "root_cause_why4": "",
            "root_cause_why5": "",
            "corrective_action": "",
            "preventive_action": "",
            "effectiveness_check": "",
            "regulatory_references": "",
        }

    generation_time = int((time.time() - start_time) * 1000)

    # Step 6: Save to database
    draft = CAPADraft(
        id=capa_id,
        deviation_description=request.deviation_description,
        deviation_summary=capa_data.get("deviation_summary", ""),
        immediate_containment=capa_data.get("immediate_containment", ""),
        root_cause_why1=capa_data.get("root_cause_why1", ""),
        root_cause_why2=capa_data.get("root_cause_why2", ""),
        root_cause_why3=capa_data.get("root_cause_why3", ""),
        root_cause_why4=capa_data.get("root_cause_why4", ""),
        root_cause_why5=capa_data.get("root_cause_why5", ""),
        corrective_action=capa_data.get("corrective_action", ""),
        preventive_action=capa_data.get("preventive_action", ""),
        effectiveness_check=capa_data.get("effectiveness_check", ""),
        regulatory_references=capa_data.get("regulatory_references", ""),
        similar_deviations_used=similar_deviations,
        sops_referenced=sops_referenced,
        model_used=llm.settings.llm_model,
        generation_time_ms=generation_time,
    )
    db.add(draft)
    await db.commit()

    return CAPAResponse(
        capa_id=capa_id,
        deviation_summary=capa_data.get("deviation_summary", ""),
        immediate_containment=capa_data.get("immediate_containment", ""),
        root_cause_analysis={
            "why1": capa_data.get("root_cause_why1", ""),
            "why2": capa_data.get("root_cause_why2", ""),
            "why3": capa_data.get("root_cause_why3", ""),
            "why4": capa_data.get("root_cause_why4", ""),
            "why5": capa_data.get("root_cause_why5", ""),
        },
        corrective_action=capa_data.get("corrective_action", ""),
        preventive_action=capa_data.get("preventive_action", ""),
        effectiveness_check=capa_data.get("effectiveness_check", ""),
        regulatory_references=capa_data.get("regulatory_references", ""),
        similar_deviations=similar_deviations,
        sops_referenced=sops_referenced,
        model_used=llm.settings.llm_model,
        generation_time_ms=generation_time,
    )
