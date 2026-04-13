"""
PharmaOps Intelligence -- Audit Service
Audit readiness scoring and briefing generation.
Production-only. Computes all KPIs from real database and OpenSearch data.
"""
from typing import Dict, Any, List
from datetime import datetime, timedelta
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from config import get_settings
from models.database import Document, CAPADraft, AuditSnapshot


class AuditService:
    """Audit readiness scoring and analysis service."""

    def __init__(self, db: AsyncSession = None, search_service=None, graph_service=None):
        self.settings = get_settings()
        self.db = db
        self.search = search_service
        self.graph = graph_service

    async def get_kpis(self) -> Dict[str, Any]:
        """Compute current KPI data from database and OpenSearch."""
        if not self.db:
            return self._empty_kpis()

        # Count open deviations
        result = await self.db.execute(
            select(func.count(Document.id)).where(
                and_(Document.doc_type == "deviation", Document.capa_status.in_(["open", "in_progress"]))
            )
        )
        open_deviations = result.scalar() or 0

        # Count critical deviations
        result = await self.db.execute(
            select(func.count(Document.id)).where(
                and_(Document.doc_type == "deviation", Document.severity == "critical", Document.capa_status.in_(["open", "in_progress"]))
            )
        )
        critical_deviations = result.scalar() or 0

        # Count overdue CAPAs
        result = await self.db.execute(
            select(func.count(Document.id)).where(
                and_(Document.doc_type == "capa", Document.capa_status == "overdue")
            )
        )
        overdue_capas = result.scalar() or 0

        # Count total CAPAs
        result = await self.db.execute(
            select(func.count(Document.id)).where(Document.doc_type == "capa")
        )
        total_capas = result.scalar() or 0

        # Count SOPs overdue for review (not reviewed in 12+ months)
        twelve_months_ago = datetime.utcnow() - timedelta(days=365)
        result = await self.db.execute(
            select(func.count(Document.id)).where(
                and_(Document.doc_type == "sop", Document.event_date < twelve_months_ago)
            )
        )
        sop_review_alerts = result.scalar() or 0

        # Count repeat root causes (root_cause_category appearing 3+ times)
        result = await self.db.execute(
            select(Document.root_cause_category, func.count(Document.id).label("cnt"))
            .where(and_(Document.doc_type == "deviation", Document.root_cause_category.isnot(None)))
            .group_by(Document.root_cause_category)
            .having(func.count(Document.id) >= 3)
        )
        repeat_root_causes = len(result.all())

        # Total indexed documents
        result = await self.db.execute(
            select(func.count(Document.id)).where(Document.status == "indexed")
        )
        total_documents = result.scalar() or 0

        score_data = self._compute_score(
            open_deviations, critical_deviations, overdue_capas,
            total_capas, sop_review_alerts, repeat_root_causes
        )

        return {
            "audit_readiness_score": score_data["readiness_score"],
            "score_rationale": score_data["rationale"],
            "open_deviations": open_deviations,
            "critical_deviations": critical_deviations,
            "overdue_capas": overdue_capas,
            "total_capas": total_capas,
            "sop_review_alerts": sop_review_alerts,
            "repeat_root_causes": repeat_root_causes,
            "total_documents": total_documents,
            "score_breakdown": score_data,
            "last_updated": datetime.utcnow().isoformat(),
        }

    async def get_trends(self) -> Dict[str, Any]:
        """Compute trend data from database."""
        if not self.db:
            return {"deviation_trends": [], "root_cause_distribution": [], "capa_closure_rates": [], "product_line_comparison": []}

        # Deviation trends by month (last 6 months)
        six_months_ago = datetime.utcnow() - timedelta(days=180)
        result = await self.db.execute(
            select(
                func.date_trunc('month', Document.event_date).label('month'),
                func.count(Document.id).label('count')
            )
            .where(and_(Document.doc_type == "deviation", Document.event_date >= six_months_ago))
            .group_by(func.date_trunc('month', Document.event_date))
            .order_by(func.date_trunc('month', Document.event_date))
        )
        deviation_trends = [
            {"date": row.month.strftime("%Y-%m") if row.month else "", "value": row.count}
            for row in result.all()
        ]

        # Root cause distribution
        result = await self.db.execute(
            select(Document.root_cause_category, func.count(Document.id).label("cnt"))
            .where(and_(Document.doc_type == "deviation", Document.root_cause_category.isnot(None)))
            .group_by(Document.root_cause_category)
            .order_by(func.count(Document.id).desc())
        )
        root_cause_rows = result.all()
        total_rc = sum(r.cnt for r in root_cause_rows) or 1
        root_cause_distribution = [
            {"category": r.root_cause_category or "Unknown", "count": r.cnt, "percentage": round((r.cnt / total_rc) * 100)}
            for r in root_cause_rows
        ]

        # CAPA closure rates by product line
        result = await self.db.execute(
            select(
                Document.product_line,
                Document.capa_status,
                func.count(Document.id).label("cnt")
            )
            .where(and_(Document.doc_type == "capa", Document.product_line.isnot(None)))
            .group_by(Document.product_line, Document.capa_status)
        )
        capa_data = {}
        for row in result.all():
            pl = row.product_line or "Unknown"
            if pl not in capa_data:
                capa_data[pl] = {"product_line": pl, "closed_on_time": 0, "overdue": 0, "open": 0}
            if row.capa_status == "closed":
                capa_data[pl]["closed_on_time"] = row.cnt
            elif row.capa_status == "overdue":
                capa_data[pl]["overdue"] = row.cnt
            else:
                capa_data[pl]["open"] += row.cnt
        capa_closure_rates = list(capa_data.values())

        # Product line comparison
        result = await self.db.execute(
            select(
                Document.product_line,
                Document.severity,
                func.count(Document.id).label("cnt")
            )
            .where(and_(Document.doc_type == "deviation", Document.product_line.isnot(None)))
            .group_by(Document.product_line, Document.severity)
        )
        pl_data = {}
        for row in result.all():
            pl = row.product_line or "Unknown"
            if pl not in pl_data:
                pl_data[pl] = {"product_line": pl, "total_deviations": 0, "critical": 0, "major": 0, "minor": 0}
            pl_data[pl]["total_deviations"] += row.cnt
            if row.severity in pl_data[pl]:
                pl_data[pl][row.severity] = row.cnt
        product_line_comparison = list(pl_data.values())

        return {
            "deviation_trends": deviation_trends,
            "root_cause_distribution": root_cause_distribution,
            "capa_closure_rates": capa_closure_rates,
            "product_line_comparison": product_line_comparison,
        }

    async def get_open_items(self) -> List[Dict[str, Any]]:
        """Get all open deviations and CAPAs from database."""
        if not self.db:
            return []

        result = await self.db.execute(
            select(Document)
            .where(
                and_(
                    Document.doc_type.in_(["deviation", "capa"]),
                    Document.capa_status.in_(["open", "in_progress", "overdue"])
                )
            )
            .order_by(Document.created_at.desc())
            .limit(50)
        )
        docs = result.scalars().all()

        items = []
        now = datetime.utcnow()
        for doc in docs:
            days_open = (now - doc.created_at).days if doc.created_at else 0
            items.append({
                "id": doc.batch_number or doc.sop_number or doc.id[:12],
                "type": doc.doc_type,
                "description": doc.filename,
                "severity": doc.severity or "minor",
                "days_open": days_open,
                "responsible_team": doc.product_line or "Unassigned",
                "product_line": doc.product_line or "N/A",
                "overdue": doc.capa_status == "overdue" or days_open > 30,
            })
        return items

    async def get_sop_alerts(self) -> List[Dict[str, Any]]:
        """Get SOPs that are overdue for review from database."""
        if not self.db:
            return []

        twelve_months_ago = datetime.utcnow() - timedelta(days=365)
        result = await self.db.execute(
            select(Document)
            .where(
                and_(Document.doc_type == "sop", Document.event_date < twelve_months_ago)
            )
            .order_by(Document.event_date.asc())
        )
        docs = result.scalars().all()

        alerts = []
        now = datetime.utcnow()
        for doc in docs:
            months_overdue = ((now - doc.event_date).days // 30) - 12 if doc.event_date else 0
            alerts.append({
                "sop_number": doc.sop_number or doc.filename,
                "title": doc.filename,
                "version": doc.sop_version or "v1",
                "last_reviewed": doc.event_date.strftime("%Y-%m-%d") if doc.event_date else "Unknown",
                "months_overdue": max(0, months_overdue),
                "owner": doc.product_line or "Unassigned",
                "status": "red" if months_overdue > 6 else "yellow",
            })
        return alerts

    def _compute_score(
        self, open_deviations, critical_deviations, overdue_capas,
        total_capas, sop_review_alerts, repeat_root_causes
    ) -> Dict[str, Any]:
        """Compute the Audit Readiness Score (0-100) with component breakdown."""
        overdue_capa_pct = (overdue_capas / max(total_capas, 1)) * 100
        overdue_capa_score = max(0, 100 - overdue_capa_pct * 5)
        repeat_rc_score = max(0, 100 - repeat_root_causes * 20)
        sop_score = max(0, 100 - sop_review_alerts * 15)
        critical_score = max(0, 100 - critical_deviations * 25)
        open_dev_score = max(0, 100 - open_deviations * 5)

        readiness = (
            overdue_capa_score * 0.30 +
            repeat_rc_score * 0.20 +
            sop_score * 0.20 +
            critical_score * 0.15 +
            open_dev_score * 0.15
        )

        parts = []
        if overdue_capas > 0:
            parts.append(f"{overdue_capas} overdue CAPAs")
        if repeat_root_causes > 0:
            parts.append(f"{repeat_root_causes} repeat root cause patterns")
        if sop_review_alerts > 0:
            parts.append(f"{sop_review_alerts} SOPs past review date")
        if critical_deviations > 0:
            parts.append(f"{critical_deviations} critical open deviations")
        rationale = ", ".join(parts) + "." if parts else "All metrics within acceptable range."

        return {
            "readiness_score": round(readiness, 1),
            "rationale": rationale,
            "overdue_capa_score": round(overdue_capa_score, 1),
            "repeat_root_cause_score": round(repeat_rc_score, 1),
            "sop_review_score": round(sop_score, 1),
            "open_critical_score": round(critical_score, 1),
            "open_deviation_score": round(open_dev_score, 1),
        }

    def _empty_kpis(self):
        """Return empty KPIs when database session is not available."""
        return {
            "audit_readiness_score": 0,
            "score_rationale": "No data available. Upload documents to begin analysis.",
            "open_deviations": 0, "critical_deviations": 0,
            "overdue_capas": 0, "total_capas": 0,
            "sop_review_alerts": 0, "repeat_root_causes": 0,
            "total_documents": 0,
            "score_breakdown": self._compute_score(0, 0, 0, 0, 0, 0),
            "last_updated": datetime.utcnow().isoformat(),
        }
