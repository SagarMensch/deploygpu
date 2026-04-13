"""
PharmaOps Intelligence -- Dashboard Router
All KPIs computed from real database and OpenSearch.
"""
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from models.database import get_db
from services.audit_service import AuditService
from services.search_service import SearchService

router = APIRouter(tags=["Dashboard"])


@router.get("/dashboard/kpis")
async def get_dashboard_kpis(db: AsyncSession = Depends(get_db)):
    """Get current audit readiness KPIs from database."""
    search = SearchService()
    audit = AuditService(db=db, search_service=search)
    return await audit.get_kpis()


@router.get("/dashboard/trends")
async def get_dashboard_trends(db: AsyncSession = Depends(get_db)):
    """Get trend data for dashboard charts from database."""
    audit = AuditService(db=db)
    return await audit.get_trends()


@router.get("/dashboard/open-items")
async def get_open_items(db: AsyncSession = Depends(get_db)):
    """Get all open deviations and CAPAs from database."""
    audit = AuditService(db=db)
    items = await audit.get_open_items()
    return {"items": items, "total": len(items)}


@router.get("/dashboard/sop-alerts")
async def get_sop_alerts(db: AsyncSession = Depends(get_db)):
    """Get SOPs that are overdue for review from database."""
    audit = AuditService(db=db)
    alerts = await audit.get_sop_alerts()
    return {"alerts": alerts, "total": len(alerts)}
