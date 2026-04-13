"""
PharmaOps Intelligence -- Ingest Service
Document parsing, chunking, embedding, and indexing pipeline.
Uses Docling for OCR and document processing.
Production-only. No mocks.
"""
import uuid
import re
from typing import Dict, Any, List, Optional
from datetime import datetime
from loguru import logger

from config import get_settings


class IngestService:
    """Document ingestion pipeline: parse -> chunk -> embed -> index."""

    def __init__(self, search_service=None, embedding_service=None, graph_service=None):
        self.settings = get_settings()
        self.search = search_service
        self.embeddings = embedding_service
        self.graph = graph_service

    async def process_document(
        self,
        file_path: str,
        filename: str,
        doc_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Process a single document through the full ingest pipeline."""
        doc_id = doc_id or str(uuid.uuid4())

        result = {
            "doc_id": doc_id,
            "filename": filename,
            "status": "processing",
            "chunks": 0,
            "errors": [],
        }

        # Step 1: Parse document with Docling
        logger.info(f"[INGEST] Parsing document: {filename}")
        parsed = await self._parse_document(file_path)

        # Step 2: Extract metadata
        logger.info(f"[INGEST] Extracting metadata: {filename}")
        metadata = self._extract_metadata(parsed, filename)
        result["metadata"] = metadata

        # Step 3: Semantic chunking
        logger.info(f"[INGEST] Chunking document: {filename}")
        chunks = self._semantic_chunk(parsed, metadata, doc_id)
        result["chunks"] = len(chunks)

        # Step 4: Generate embeddings
        if self.embeddings:
            logger.info(f"[INGEST] Generating embeddings for {len(chunks)} chunks")
            for chunk in chunks:
                embedding = await self.embeddings.embed_document(chunk["content"])
                chunk["embedding"] = embedding

        # Step 5: Index in OpenSearch
        if self.search:
            logger.info(f"[INGEST] Indexing {len(chunks)} chunks in OpenSearch")
            indexed = await self.search.index_chunks_bulk(chunks)
            logger.info(f"[INGEST] Indexed {indexed} chunks successfully")

        # Step 6: Update knowledge graph
        if self.graph and metadata.get("doc_type") in ("deviation", "capa", "sop"):
            await self._update_graph(metadata, doc_id)

        result["status"] = "indexed"
        logger.info(f"[INGEST] Complete: {filename} ({len(chunks)} chunks)")

        return result

    async def _parse_document(self, file_path: str) -> Dict[str, Any]:
        """Parse document using Docling."""
        from docling.document_converter import DocumentConverter
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions, PdfFormatOption

        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_ocr = True
        pipeline_options.do_table_structure = True

        converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
            }
        )

        result = converter.convert(file_path)
        doc_dict = result.document.export_to_dict()

        sections = []
        for item in result.document.iterate_texts():
            sections.append({
                "text": item.text,
                "page": getattr(item.meta, "page_no", None) if hasattr(item, "meta") else None,
                "section_header": getattr(item.meta, "section_header", None) if hasattr(item, "meta") else None,
            })

        return {
            "sections": sections,
            "page_count": doc_dict.get("page_count", len(set(s.get("page", 0) for s in sections))),
            "tables": doc_dict.get("tables", []),
        }

    def _extract_metadata(self, parsed: Dict, filename: str) -> Dict[str, Any]:
        """Extract structured metadata from parsed document content."""
        full_text = " ".join(s["text"] for s in parsed.get("sections", []))
        lower_text = full_text.lower()

        # Auto-classify document type
        doc_type = "deviation"
        if "sop" in filename.lower() or "standard operating" in lower_text:
            doc_type = "sop"
        elif "capa" in filename.lower() or "corrective action" in lower_text:
            doc_type = "capa"
        elif "batch record" in lower_text or "br-" in filename.lower():
            doc_type = "batch_record"
        elif "audit" in filename.lower() or "audit report" in lower_text:
            doc_type = "audit"
        elif "regulatory" in lower_text or "ich" in lower_text or "cfr" in lower_text:
            doc_type = "regulatory_guidance"

        # Extract batch number
        batch_match = re.search(r'([A-Z]{2,4}-\d{4}-\d{3,5})', full_text)
        batch_number = batch_match.group(1) if batch_match else None

        # Extract SOP number
        sop_match = re.search(r'(SOP-[A-Z]+-\d+)', full_text)
        sop_number = sop_match.group(1) if sop_match else None

        # Extract SOP version
        version_match = re.search(r'(v\d+|Version\s+\d+)', full_text, re.IGNORECASE)
        sop_version = version_match.group(1) if version_match else None

        # Classify severity
        severity = None
        if "critical" in lower_text:
            severity = "critical"
        elif "major" in lower_text:
            severity = "major"
        elif "minor" in lower_text:
            severity = "minor"

        # Classify root cause
        root_cause = "unknown"
        root_cause_keywords = {
            "equipment": ["equipment", "machine", "calibration", "malfunction", "sensor"],
            "environmental": ["humidity", "temperature", "hvac", "environmental"],
            "process": ["process", "procedure", "parameter", "compression"],
            "material": ["material", "raw material", "excipient", "api"],
            "personnel": ["operator", "training", "human error", "personnel"],
        }
        for category, keywords in root_cause_keywords.items():
            if any(kw in lower_text for kw in keywords):
                root_cause = category
                break

        # Extract product line
        product_line = None
        product_match = re.search(r'product\s+line\s+([A-Z])', full_text, re.IGNORECASE)
        if product_match:
            product_line = f"Product Line {product_match.group(1).upper()}"

        return {
            "doc_type": doc_type,
            "batch_number": batch_number,
            "sop_number": sop_number,
            "sop_version": sop_version,
            "severity": severity,
            "root_cause_category": root_cause,
            "product_line": product_line,
            "page_count": parsed.get("page_count", 0),
            "filename": filename,
        }

    def _semantic_chunk(self, parsed: Dict, metadata: Dict, doc_id: str) -> List[Dict[str, Any]]:
        """Split document into semantic chunks based on section structure."""
        chunks = []
        sections = parsed.get("sections", [])

        for section in sections:
            text = section.get("text", "").strip()
            if not text or len(text) < 20:
                continue

            max_chunk_size = 1000
            if len(text) > max_chunk_size:
                words = text.split()
                current_chunk = []
                current_len = 0

                for word in words:
                    current_chunk.append(word)
                    current_len += len(word) + 1

                    if current_len >= max_chunk_size:
                        chunk_text = " ".join(current_chunk)
                        chunks.append(self._create_chunk(
                            chunk_text, doc_id, metadata,
                            section.get("page"), section.get("section_header"),
                        ))
                        current_chunk = []
                        current_len = 0

                if current_chunk:
                    chunk_text = " ".join(current_chunk)
                    chunks.append(self._create_chunk(
                        chunk_text, doc_id, metadata,
                        section.get("page"), section.get("section_header"),
                    ))
            else:
                chunks.append(self._create_chunk(
                    text, doc_id, metadata,
                    section.get("page"), section.get("section_header"),
                ))

        return chunks

    def _create_chunk(
        self, text: str, doc_id: str, metadata: Dict,
        page: Optional[int] = None, section_header: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a single chunk document for indexing."""
        return {
            "chunk_id": str(uuid.uuid4()),
            "doc_id": doc_id,
            "content": text,
            "doc_type": metadata.get("doc_type"),
            "batch_number": metadata.get("batch_number"),
            "product_line": metadata.get("product_line"),
            "root_cause_category": metadata.get("root_cause_category"),
            "severity": metadata.get("severity"),
            "event_date": datetime.utcnow().isoformat(),
            "sop_version": metadata.get("sop_version"),
            "page_number": page,
            "filename": metadata.get("filename"),
        }

    async def _update_graph(self, metadata: Dict, doc_id: str):
        """Update the Neo4j knowledge graph with document metadata."""
        if not self.graph:
            return

        doc_type = metadata.get("doc_type")

        if doc_type == "deviation":
            await self.graph.create_deviation({
                "doc_id": doc_id,
                "batch_number": metadata.get("batch_number", ""),
                "product_line": metadata.get("product_line", ""),
                "event_date": datetime.utcnow().isoformat(),
                "severity": metadata.get("severity", "minor"),
                "root_cause_category": metadata.get("root_cause_category", "unknown"),
                "description": f"Deviation from {metadata.get('filename', '')}",
                "status": "open",
            })

        elif doc_type == "sop":
            await self.graph.create_sop({
                "doc_id": doc_id,
                "sop_number": metadata.get("sop_number", ""),
                "title": metadata.get("filename", ""),
                "version": metadata.get("sop_version", "v1"),
                "last_reviewed": datetime.utcnow().isoformat(),
                "department": "Quality Assurance",
            })

        elif doc_type == "capa":
            await self.graph.create_capa({
                "doc_id": doc_id,
                "deviation_doc_id": "",
                "status": "open",
                "corrective_action": "",
                "preventive_action": "",
                "target_date": "",
            })
