"""
PharmaOps Intelligence — Neo4j Graph Models
Knowledge graph schema for cross-document linking and GraphRAG.
"""
from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime


@dataclass
class DeviationNode:
    """Deviation event in the knowledge graph."""
    doc_id: str
    batch_number: str
    product_line: str
    event_date: str
    severity: str  # critical | major | minor
    root_cause_category: str
    description: str
    status: str  # open | closed | in_progress


@dataclass
class CAPANode:
    """CAPA record linked to a deviation."""
    doc_id: str
    deviation_doc_id: str
    status: str  # open | in_progress | closed | overdue
    corrective_action: str
    preventive_action: str
    target_date: Optional[str] = None
    effectiveness_verified: bool = False


@dataclass
class SOPNode:
    """Standard Operating Procedure."""
    doc_id: str
    sop_number: str
    title: str
    version: str
    last_reviewed: str
    department: str


@dataclass
class EquipmentNode:
    """Manufacturing equipment referenced in deviations."""
    equipment_id: str
    name: str
    equipment_type: str  # compression_machine | granulator | mixer | etc
    location: str
    last_calibration: Optional[str] = None


@dataclass
class ProductLineNode:
    """Product line (e.g., tablets, capsules, injectables)."""
    product_id: str
    name: str
    category: str  # tablet | capsule | injectable | oral_liquid
    regulatory_market: str  # domestic | export | both


@dataclass
class RootCauseNode:
    """Root cause category for pattern recognition."""
    category: str
    subcategory: str
    description: str
    occurrence_count: int = 0


# ======================================================================
# Cypher query templates for Neo4j operations
# ======================================================================
GRAPH_QUERIES = {
    # Create deviation node
    "create_deviation": """
        MERGE (d:Deviation {doc_id: $doc_id})
        SET d.batch_number = $batch_number,
            d.product_line = $product_line,
            d.event_date = $event_date,
            d.severity = $severity,
            d.root_cause_category = $root_cause_category,
            d.description = $description,
            d.status = $status,
            d.updated_at = datetime()
        RETURN d
    """,

    # Create CAPA and link to deviation
    "create_capa": """
        MERGE (c:CAPA {doc_id: $doc_id})
        SET c.status = $status,
            c.corrective_action = $corrective_action,
            c.preventive_action = $preventive_action,
            c.target_date = $target_date,
            c.updated_at = datetime()
        WITH c
        MATCH (d:Deviation {doc_id: $deviation_doc_id})
        MERGE (d)-[:HAS_CAPA]->(c)
        RETURN c, d
    """,

    # Create SOP node
    "create_sop": """
        MERGE (s:SOP {doc_id: $doc_id})
        SET s.sop_number = $sop_number,
            s.title = $title,
            s.version = $version,
            s.last_reviewed = $last_reviewed,
            s.department = $department,
            s.updated_at = datetime()
        RETURN s
    """,

    # Link deviation to SOP
    "link_deviation_sop": """
        MATCH (d:Deviation {doc_id: $deviation_doc_id})
        MATCH (s:SOP {sop_number: $sop_number})
        MERGE (d)-[:REFERENCES_SOP]->(s)
        RETURN d, s
    """,

    # Link deviation to equipment
    "link_deviation_equipment": """
        MATCH (d:Deviation {doc_id: $deviation_doc_id})
        MERGE (e:Equipment {name: $equipment_name})
        SET e.equipment_type = $equipment_type,
            e.location = $location
        MERGE (d)-[:OCCURRED_ON]->(e)
        RETURN d, e
    """,

    # Link deviation to product line
    "link_deviation_product": """
        MATCH (d:Deviation {doc_id: $deviation_doc_id})
        MERGE (p:ProductLine {name: $product_line})
        MERGE (d)-[:BELONGS_TO]->(p)
        RETURN d, p
    """,

    # Link deviation to root cause
    "link_deviation_root_cause": """
        MATCH (d:Deviation {doc_id: $deviation_doc_id})
        MERGE (r:RootCause {category: $category})
        SET r.occurrence_count = COALESCE(r.occurrence_count, 0) + 1
        MERGE (d)-[:HAS_ROOT_CAUSE]->(r)
        RETURN d, r
    """,

    # Find similar deviations via shared equipment/root cause
    "find_similar_deviations": """
        MATCH (d:Deviation {doc_id: $doc_id})
        OPTIONAL MATCH (d)-[:OCCURRED_ON]->(e:Equipment)<-[:OCCURRED_ON]-(similar:Deviation)
        WHERE similar.doc_id <> $doc_id
        WITH d, collect(DISTINCT similar) as equipment_similar
        OPTIONAL MATCH (d)-[:HAS_ROOT_CAUSE]->(r:RootCause)<-[:HAS_ROOT_CAUSE]-(similar2:Deviation)
        WHERE similar2.doc_id <> $doc_id
        WITH equipment_similar, collect(DISTINCT similar2) as cause_similar
        WITH equipment_similar + cause_similar as all_similar
        UNWIND all_similar as s
        RETURN DISTINCT s.doc_id as doc_id,
               s.batch_number as batch_number,
               s.severity as severity,
               s.root_cause_category as root_cause,
               s.event_date as event_date,
               s.description as description
        LIMIT 10
    """,

    # Get cross-document links for a deviation
    "get_deviation_context": """
        MATCH (d:Deviation {doc_id: $doc_id})
        OPTIONAL MATCH (d)-[:HAS_CAPA]->(c:CAPA)
        OPTIONAL MATCH (d)-[:REFERENCES_SOP]->(s:SOP)
        OPTIONAL MATCH (d)-[:OCCURRED_ON]->(e:Equipment)
        OPTIONAL MATCH (d)-[:BELONGS_TO]->(p:ProductLine)
        OPTIONAL MATCH (d)-[:HAS_ROOT_CAUSE]->(r:RootCause)
        RETURN d, collect(DISTINCT c) as capas,
               collect(DISTINCT s) as sops,
               collect(DISTINCT e) as equipment,
               collect(DISTINCT p) as products,
               collect(DISTINCT r) as root_causes
    """,

    # Root cause pattern analysis
    "root_cause_patterns": """
        MATCH (r:RootCause)<-[:HAS_ROOT_CAUSE]-(d:Deviation)
        WITH r.category as category, count(d) as count,
             collect(d.product_line) as products,
             collect(d.severity) as severities
        RETURN category, count, products, severities
        ORDER BY count DESC
    """,

    # Equipment risk analysis
    "equipment_risk": """
        MATCH (e:Equipment)<-[:OCCURRED_ON]-(d:Deviation)
        WITH e.name as equipment, count(d) as deviation_count,
             collect(d.severity) as severities,
             collect(d.root_cause_category) as root_causes
        RETURN equipment, deviation_count, severities, root_causes
        ORDER BY deviation_count DESC
        LIMIT 10
    """,

    # Product line deviation overview
    "product_line_overview": """
        MATCH (p:ProductLine)<-[:BELONGS_TO]-(d:Deviation)
        OPTIONAL MATCH (d)-[:HAS_CAPA]->(c:CAPA)
        WITH p.name as product_line,
             count(DISTINCT d) as total_deviations,
             count(DISTINCT CASE WHEN d.severity = 'critical' THEN d END) as critical_count,
             count(DISTINCT CASE WHEN c.status = 'overdue' THEN c END) as overdue_capas
        RETURN product_line, total_deviations, critical_count, overdue_capas
        ORDER BY total_deviations DESC
    """
}
