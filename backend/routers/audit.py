"""
PharmaOps Intelligence -- Audit Router
POST /audit/briefing - Generate audit readiness briefing from real data.
"""
import uuid
import time
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from models.database import get_db, AuditSnapshot
from models.schemas import AuditBriefingRequest
from services.llm_service import LLMService
from services.audit_service import AuditService

router = APIRouter(tags=["Audit"])


@router.post("/audit/briefing")
async def generate_audit_briefing(
    request: AuditBriefingRequest,
    db: AsyncSession = Depends(get_db),
):
    """Generate an on-demand audit readiness briefing from real facility data."""
    briefing_id = str(uuid.uuid4())
    start_time = time.time()

    audit = AuditService(db=db)
    llm = LLMService()

    # Gather real data
    kpis = await audit.get_kpis()
    open_items = await audit.get_open_items()
    sop_alerts = await audit.get_sop_alerts()

    # Build context for LLM from real data
    context = f"""FACILITY DATA FOR AUDIT BRIEFING:

Regulatory Body: {request.regulatory_body.value.upper()}

CURRENT METRICS:
- Audit Readiness Score: {kpis['audit_readiness_score']}/100
- Open Deviations: {kpis['open_deviations']} (Critical: {kpis['critical_deviations']})
- Total CAPAs: {kpis['total_capas']} (Overdue: {kpis['overdue_capas']})
- SOP Review Alerts: {kpis['sop_review_alerts']}
- Repeat Root Causes: {kpis['repeat_root_causes']}

OPEN ITEMS:
"""
    for item in open_items:
        context += f"- {item['id']}: {item['description']} | Severity: {item['severity']} | Days Open: {item['days_open']} | {'OVERDUE' if item['overdue'] else 'On Track'}\n"

    context += "\nSOP REVIEW ALERTS:\n"
    for alert in sop_alerts:
        context += f"- {alert['sop_number']}: {alert['title']} | Last Reviewed: {alert['last_reviewed']} | Months Overdue: {alert['months_overdue']} | Status: {alert['status'].upper()}\n"

    # Generate briefing via LLM
    raw_briefing = await llm.generate(
        prompt_type="audit_briefing",
        user_message=f"Generate a {request.regulatory_body.value.upper()} audit readiness briefing based on the current facility data.",
        context=context,
        stream=False,
    )

    generation_time = int((time.time() - start_time) * 1000)
    score_data = kpis.get("score_breakdown", {})

    # Save snapshot
    snapshot = AuditSnapshot(
        id=briefing_id,
        readiness_score=kpis["audit_readiness_score"],
        score_rationale=kpis.get("score_rationale", ""),
        overdue_capa_score=score_data.get("overdue_capa_score", 0),
        repeat_root_cause_score=score_data.get("repeat_root_cause_score", 0),
        sop_review_score=score_data.get("sop_review_score", 0),
        open_critical_score=score_data.get("open_critical_score", 0),
        unresolved_audit_score=score_data.get("open_deviation_score", 0),
        total_deviations=kpis.get("open_deviations", 0),
        open_deviations=kpis.get("open_deviations", 0),
        critical_deviations=kpis.get("critical_deviations", 0),
        total_capas=kpis.get("total_capas", 0),
        overdue_capas=kpis.get("overdue_capas", 0),
        sops_overdue_review=kpis.get("sop_review_alerts", 0),
        repeat_root_causes=kpis.get("repeat_root_causes", 0),
    )
    db.add(snapshot)
    await db.commit()

    return {
        "briefing_id": briefing_id,
        "regulatory_body": request.regulatory_body.value,
        "audit_readiness_score": kpis["audit_readiness_score"],
        "score_breakdown": score_data,
        "briefing_text": raw_briefing,
        "kpis": kpis,
        "open_items": open_items,
        "sop_alerts": sop_alerts,
        "generated_at": datetime.utcnow().isoformat(),
        "model_used": llm.settings.llm_model,
        "generation_time_ms": generation_time,
    }
