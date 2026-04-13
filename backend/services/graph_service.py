"""
PharmaOps Intelligence -- Neo4j Graph Service
Knowledge graph operations for cross-document linking and GraphRAG.
"""
from typing import Dict, Any, List, Optional
from loguru import logger

from config import get_settings
from models.graph import GRAPH_QUERIES


class GraphService:
    """Neo4j graph database service for knowledge graph operations."""

    def __init__(self):
        self.settings = get_settings()
        self.driver = None
        self._connect()

    def _connect(self):
        """Establish Neo4j connection."""
        try:
            from neo4j import AsyncGraphDatabase
            self.driver = AsyncGraphDatabase.driver(
                self.settings.neo4j_uri,
                auth=(self.settings.neo4j_username, self.settings.neo4j_password),
            )
        except Exception as e:
            logger.warning(f"Neo4j connection failed: {e}")
            self.driver = None

    async def verify_connection(self):
        """Verify Neo4j connectivity."""
        if not self.driver:
            raise ConnectionError("Neo4j driver not initialized")
        async with self.driver.session(database=self.settings.neo4j_database) as session:
            result = await session.run("RETURN 1 as n")
            record = await result.single()
            if record["n"] != 1:
                raise ConnectionError("Neo4j verification failed")

    async def close(self):
        """Close Neo4j connection."""
        if self.driver:
            await self.driver.close()

    async def create_deviation(self, data: Dict[str, Any]) -> bool:
        """Create a Deviation node in the knowledge graph."""
        if not self.driver:
            return False
        try:
            async with self.driver.session(database=self.settings.neo4j_database) as session:
                await session.run(GRAPH_QUERIES["create_deviation"], **data)

                # Link to product line
                if data.get("product_line"):
                    await session.run(
                        GRAPH_QUERIES["link_deviation_product"],
                        deviation_doc_id=data["doc_id"],
                        product_line=data["product_line"],
                    )

                # Link to root cause
                if data.get("root_cause_category"):
                    await session.run(
                        GRAPH_QUERIES["link_deviation_root_cause"],
                        deviation_doc_id=data["doc_id"],
                        category=data["root_cause_category"],
                    )

            return True
        except Exception as e:
            logger.error(f"Neo4j create_deviation error: {e}")
            return False

    async def create_capa(self, data: Dict[str, Any]) -> bool:
        """Create a CAPA node and link it to its deviation."""
        if not self.driver:
            return False
        try:
            async with self.driver.session(database=self.settings.neo4j_database) as session:
                await session.run(GRAPH_QUERIES["create_capa"], **data)
            return True
        except Exception as e:
            logger.error(f"Neo4j create_capa error: {e}")
            return False

    async def create_sop(self, data: Dict[str, Any]) -> bool:
        """Create an SOP node in the knowledge graph."""
        if not self.driver:
            return False
        try:
            async with self.driver.session(database=self.settings.neo4j_database) as session:
                await session.run(GRAPH_QUERIES["create_sop"], **data)
            return True
        except Exception as e:
            logger.error(f"Neo4j create_sop error: {e}")
            return False

    async def link_deviation_to_sop(self, deviation_doc_id: str, sop_number: str) -> bool:
        """Link a deviation to a referenced SOP."""
        if not self.driver:
            return False
        try:
            async with self.driver.session(database=self.settings.neo4j_database) as session:
                await session.run(
                    GRAPH_QUERIES["link_deviation_sop"],
                    deviation_doc_id=deviation_doc_id,
                    sop_number=sop_number,
                )
            return True
        except Exception as e:
            logger.error(f"Neo4j link error: {e}")
            return False

    async def link_deviation_to_equipment(
        self, deviation_doc_id: str, equipment_name: str,
        equipment_type: str = "unknown", location: str = ""
    ) -> bool:
        """Link a deviation to equipment involved."""
        if not self.driver:
            return False
        try:
            async with self.driver.session(database=self.settings.neo4j_database) as session:
                await session.run(
                    GRAPH_QUERIES["link_deviation_equipment"],
                    deviation_doc_id=deviation_doc_id,
                    equipment_name=equipment_name,
                    equipment_type=equipment_type,
                    location=location,
                )
            return True
        except Exception as e:
            logger.error(f"Neo4j link error: {e}")
            return False

    async def find_similar_deviations(self, doc_id: str) -> List[Dict[str, Any]]:
        """Find deviations similar to a given deviation via graph traversal."""
        if not self.driver:
            return []
        try:
            async with self.driver.session(database=self.settings.neo4j_database) as session:
                result = await session.run(
                    GRAPH_QUERIES["find_similar_deviations"],
                    doc_id=doc_id,
                )
                records = await result.data()
                return records
        except Exception as e:
            logger.error(f"Neo4j similar deviations error: {e}")
            return []

    async def get_deviation_context(self, doc_id: str) -> Dict[str, Any]:
        """Get full context for a deviation: linked CAPAs, SOPs, equipment."""
        if not self.driver:
            return {}
        try:
            async with self.driver.session(database=self.settings.neo4j_database) as session:
                result = await session.run(
                    GRAPH_QUERIES["get_deviation_context"],
                    doc_id=doc_id,
                )
                record = await result.single()
                if record:
                    return dict(record)
                return {}
        except Exception as e:
            logger.error(f"Neo4j deviation context error: {e}")
            return {}

    async def get_root_cause_patterns(self) -> List[Dict[str, Any]]:
        """Get root cause pattern analysis across all deviations."""
        if not self.driver:
            return []
        try:
            async with self.driver.session(database=self.settings.neo4j_database) as session:
                result = await session.run(GRAPH_QUERIES["root_cause_patterns"])
                return await result.data()
        except Exception as e:
            logger.error(f"Neo4j root cause patterns error: {e}")
            return []

    async def get_equipment_risk(self) -> List[Dict[str, Any]]:
        """Get equipment risk analysis based on deviation frequency."""
        if not self.driver:
            return []
        try:
            async with self.driver.session(database=self.settings.neo4j_database) as session:
                result = await session.run(GRAPH_QUERIES["equipment_risk"])
                return await result.data()
        except Exception as e:
            logger.error(f"Neo4j equipment risk error: {e}")
            return []

    async def get_product_line_overview(self) -> List[Dict[str, Any]]:
        """Get product line deviation overview."""
        if not self.driver:
            return []
        try:
            async with self.driver.session(database=self.settings.neo4j_database) as session:
                result = await session.run(GRAPH_QUERIES["product_line_overview"])
                return await result.data()
        except Exception as e:
            logger.error(f"Neo4j product line overview error: {e}")
            return []
