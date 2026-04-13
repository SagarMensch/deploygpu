"""
PharmaOps Intelligence -- Search Service
OpenSearch hybrid search: BM25 keyword + kNN vector with RRF fusion.
Production-only. No mocks.
"""
import uuid
from typing import List, Dict, Any, Optional
from loguru import logger
from opensearchpy import OpenSearch

from config import get_settings


class SearchService:
    """OpenSearch hybrid search service with BM25 + kNN and RRF fusion."""

    def __init__(self):
        self.settings = get_settings()
        self.client = OpenSearch(
            hosts=[self.settings.opensearch_url],
            http_auth=(self.settings.opensearch_user, self.settings.opensearch_password),
            use_ssl=self.settings.opensearch_url.startswith("https"),
            verify_certs=False,
            ssl_show_warn=False,
        )

    async def initialize_indices(self):
        """Create OpenSearch indices with proper mappings if they do not exist."""
        chunks_mapping = {
            "settings": {
                "index": {
                    "knn": True,
                    "knn.algo_param.ef_search": 256,
                    "number_of_shards": 1,
                    "number_of_replicas": 0,
                },
                "analysis": {
                    "analyzer": {
                        "pharma_analyzer": {
                            "type": "custom",
                            "tokenizer": "standard",
                            "filter": ["lowercase", "stop", "snowball"],
                        }
                    }
                }
            },
            "mappings": {
                "properties": {
                    "chunk_id": {"type": "keyword"},
                    "doc_id": {"type": "keyword"},
                    "content": {"type": "text", "analyzer": "pharma_analyzer"},
                    "embedding": {
                        "type": "knn_vector",
                        "dimension": self.settings.embedding_dim,
                        "method": {
                            "name": "hnsw",
                            "space_type": "cosinesimil",
                            "engine": "nmslib",
                            "parameters": {"ef_construction": 512, "m": 16}
                        }
                    },
                    "doc_type": {"type": "keyword"},
                    "batch_number": {"type": "keyword"},
                    "product_line": {"type": "keyword"},
                    "root_cause_category": {"type": "keyword"},
                    "severity": {"type": "keyword"},
                    "capa_status": {"type": "keyword"},
                    "event_date": {"type": "date"},
                    "sop_version": {"type": "keyword"},
                    "page_number": {"type": "integer"},
                    "filename": {"type": "keyword"},
                }
            }
        }

        index_name = self.settings.opensearch_index_chunks
        if not self.client.indices.exists(index=index_name):
            self.client.indices.create(index=index_name, body=chunks_mapping)
            logger.info(f"Created OpenSearch index: {index_name}")
        else:
            logger.info(f"OpenSearch index exists: {index_name}")

    async def hybrid_search(
        self,
        query_text: str,
        query_embedding: List[float],
        filters: Optional[Dict[str, Any]] = None,
        top_k: int = 20,
    ) -> List[Dict[str, Any]]:
        """Execute hybrid search: BM25 + kNN with RRF fusion."""
        body = {
            "query": {
                "hybrid": {
                    "queries": [
                        {"match": {"content": {"query": query_text, "boost": 0.3}}},
                        {"knn": {"embedding": {"vector": query_embedding, "k": top_k}}}
                    ]
                }
            },
            "_source": [
                "chunk_id", "doc_id", "content", "doc_type", "batch_number",
                "product_line", "root_cause_category", "severity",
                "event_date", "page_number", "sop_version", "filename",
            ],
            "size": top_k,
        }

        if filters:
            filter_clauses = []
            for key, value in filters.items():
                if value is not None:
                    if key in ("date_from", "date_to"):
                        range_filter = {"range": {"event_date": {}}}
                        if key == "date_from":
                            range_filter["range"]["event_date"]["gte"] = value
                        else:
                            range_filter["range"]["event_date"]["lte"] = value
                        filter_clauses.append(range_filter)
                    else:
                        filter_clauses.append({"term": {key: value}})
            if filter_clauses:
                body["post_filter"] = {"bool": {"filter": filter_clauses}}

        result = self.client.search(
            index=self.settings.opensearch_index_chunks,
            body=body,
        )
        hits = []
        for hit in result["hits"]["hits"]:
            doc = hit["_source"]
            doc["score"] = hit["_score"]
            hits.append(doc)
        return hits

    async def index_chunk(self, chunk: Dict[str, Any]) -> bool:
        """Index a single document chunk."""
        self.client.index(
            index=self.settings.opensearch_index_chunks,
            id=chunk.get("chunk_id", str(uuid.uuid4())),
            body=chunk,
        )
        return True

    async def index_chunks_bulk(self, chunks: List[Dict[str, Any]]) -> int:
        """Bulk index multiple document chunks."""
        from opensearchpy.helpers import bulk

        actions = []
        for chunk in chunks:
            actions.append({
                "_index": self.settings.opensearch_index_chunks,
                "_id": chunk.get("chunk_id", str(uuid.uuid4())),
                "_source": chunk,
            })

        success, errors = bulk(self.client, actions)
        if errors:
            logger.warning(f"Bulk indexing had {len(errors)} errors")
        return success

    async def delete_document_chunks(self, doc_id: str) -> int:
        """Delete all chunks belonging to a document."""
        result = self.client.delete_by_query(
            index=self.settings.opensearch_index_chunks,
            body={"query": {"term": {"doc_id": doc_id}}},
        )
        return result.get("deleted", 0)

    async def get_document_count(self) -> int:
        """Get total chunk count in the index."""
        result = self.client.count(index=self.settings.opensearch_index_chunks)
        return result["count"]

    async def get_aggregations(self) -> Dict[str, Any]:
        """Get aggregated stats for dashboard KPIs."""
        body = {
            "size": 0,
            "aggs": {
                "by_doc_type": {"terms": {"field": "doc_type", "size": 10}},
                "by_severity": {"terms": {"field": "severity", "size": 10}},
                "by_root_cause": {"terms": {"field": "root_cause_category", "size": 10}},
                "by_product_line": {"terms": {"field": "product_line", "size": 10}},
                "by_capa_status": {"terms": {"field": "capa_status", "size": 10}},
                "by_month": {
                    "date_histogram": {
                        "field": "event_date",
                        "calendar_interval": "month",
                        "min_doc_count": 0,
                    }
                },
            }
        }
        result = self.client.search(
            index=self.settings.opensearch_index_chunks,
            body=body,
        )
        return result.get("aggregations", {})
