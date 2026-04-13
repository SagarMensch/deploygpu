"""
PharmaOps Intelligence — Pydantic Schemas
Request/Response models for the API.
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# ======================================================================
# Enums
# ======================================================================
class DocType(str, Enum):
    DEVIATION = "deviation"
    CAPA = "capa"
    SOP = "sop"
    BATCH_RECORD = "batch_record"
    AUDIT = "audit"
    REGULATORY = "regulatory_guidance"


class Severity(str, Enum):
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"
    PLANNED = "planned"


class RootCauseCategory(str, Enum):
    EQUIPMENT = "equipment"
    PROCESS = "process"
    MATERIAL = "material"
    PERSONNEL = "personnel"
    ENVIRONMENTAL = "environmental"
    UNKNOWN = "unknown"


class CAPAStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    CLOSED = "closed"
    OVERDUE = "overdue"


class RegulatoryBody(str, Enum):
    FDA = "fda"
    WHO = "who"
    MHRA = "mhra"
    CDSCO = "cdsco"


# ======================================================================
# Ingest Schemas
# ======================================================================
class IngestResponse(BaseModel):
    job_id: str
    status: str
    message: str
    total_files: int


class IngestJobStatus(BaseModel):
    job_id: str
    status: str  # queued | processing | complete | failed
    total_files: int
    processed_files: int
    failed_files: int
    current_step: Optional[str] = None
    progress_percent: float
    error_log: List[str] = []
    created_at: datetime
    completed_at: Optional[datetime] = None


# ======================================================================
# Query Schemas
# ======================================================================
class QueryRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=5000, description="Natural language question")
    doc_type: Optional[DocType] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    product_line: Optional[str] = None
    severity: Optional[Severity] = None
    top_k: int = Field(default=5, ge=1, le=20)


class Citation(BaseModel):
    document_name: str
    doc_type: str
    page_number: Optional[int] = None
    section: Optional[str] = None
    event_date: Optional[str] = None
    relevance_score: float
    content_preview: str


class QueryResponse(BaseModel):
    query: str
    answer: str
    citations: List[Citation] = []
    model_used: str
    latency_ms: int
    query_id: str


# ======================================================================
# CAPA Schemas
# ======================================================================
class CAPARequest(BaseModel):
    deviation_description: str = Field(..., min_length=20, max_length=10000,
        description="Description of the deviation event")
    product_line: Optional[str] = None
    batch_number: Optional[str] = None


class CAPAResponse(BaseModel):
    capa_id: str
    deviation_summary: str
    immediate_containment: str
    root_cause_analysis: Dict[str, str]  # why1-5
    corrective_action: str
    preventive_action: str
    effectiveness_check: str
    regulatory_references: str
    similar_deviations: List[Dict[str, Any]] = []
    sops_referenced: List[str] = []
    model_used: str
    generation_time_ms: int


# ======================================================================
# Dashboard Schemas
# ======================================================================
class KPIData(BaseModel):
    audit_readiness_score: float
    score_rationale: str
    open_deviations: int
    critical_deviations: int
    overdue_capas: int
    total_capas: int
    sop_review_alerts: int
    repeat_root_causes: int
    total_documents: int
    last_updated: datetime


class TrendDataPoint(BaseModel):
    date: str
    value: float
    category: Optional[str] = None


class TrendData(BaseModel):
    deviation_trends: List[TrendDataPoint]
    root_cause_distribution: List[Dict[str, Any]]
    capa_closure_rates: List[Dict[str, Any]]
    product_line_comparison: List[Dict[str, Any]]


# ======================================================================
# Audit Schemas
# ======================================================================
class AuditBriefingRequest(BaseModel):
    regulatory_body: RegulatoryBody = RegulatoryBody.FDA
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    export_pdf: bool = False


class RiskItem(BaseModel):
    risk: str
    evidence: str
    severity: str
    recommendation: str


class AuditBriefingResponse(BaseModel):
    briefing_id: str
    regulatory_body: str
    audit_readiness_score: float
    score_rationale: str
    critical_risks: List[RiskItem]
    moderate_risks: List[RiskItem]
    positive_indicators: List[str]
    immediate_actions: List[Dict[str, str]]
    regulatory_context: str
    generated_at: datetime
    model_used: str
    pdf_url: Optional[str] = None


# ======================================================================
# Document Schemas
# ======================================================================
class DocumentInfo(BaseModel):
    id: str
    filename: str
    doc_type: Optional[str]
    status: str
    page_count: Optional[int]
    chunk_count: int
    batch_number: Optional[str]
    product_line: Optional[str]
    severity: Optional[str]
    event_date: Optional[datetime]
    created_at: datetime
    file_size: Optional[int]


class DocumentListResponse(BaseModel):
    documents: List[DocumentInfo]
    total: int
    page: int
    page_size: int
