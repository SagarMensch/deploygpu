"""
PharmaOps Intelligence -- FastAPI Application
Main entry point for the backend API server.
Production-only. No mocks.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from config import get_settings
from models.database import init_db, close_db
from routers import ingest, query, capa, dashboard, audit, documents


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    settings = get_settings()
    logger.info(f"Starting PharmaOps Intelligence [{settings.app_env}]")

    # Initialize PostgreSQL
    await init_db()
    logger.info("PostgreSQL connected")

    # Initialize Neo4j
    try:
        from services.graph_service import GraphService
        graph = GraphService()
        await graph.verify_connection()
        app.state.graph = graph
        logger.info("Neo4j connected")
    except Exception as e:
        logger.warning(f"Neo4j not available: {e}")
        app.state.graph = None

    # Initialize OpenSearch
    try:
        from services.search_service import SearchService
        search = SearchService()
        await search.initialize_indices()
        app.state.search = search
        logger.info("OpenSearch connected")
    except Exception as e:
        logger.warning(f"OpenSearch not available: {e}")
        app.state.search = None

    logger.info("PharmaOps Intelligence is ready")
    yield

    # Shutdown
    await close_db()
    if app.state.graph:
        await app.state.graph.close()
    logger.info("PharmaOps Intelligence stopped")


app = FastAPI(
    title="PharmaOps Intelligence",
    description="AI-Powered Deviation, CAPA & GMP Audit Intelligence -- 100% On-Premise",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def verify_api_key(request: Request):
    """Verify API key for protected endpoints."""
    if request.url.path in ["/health", "/docs", "/openapi.json", "/redoc"]:
        return
    settings = get_settings()
    api_key = request.headers.get("X-API-Key") or request.query_params.get("api_key")
    if api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


app.include_router(ingest.router, prefix="/api", dependencies=[Depends(verify_api_key)])
app.include_router(query.router, prefix="/api", dependencies=[Depends(verify_api_key)])
app.include_router(capa.router, prefix="/api", dependencies=[Depends(verify_api_key)])
app.include_router(dashboard.router, prefix="/api", dependencies=[Depends(verify_api_key)])
app.include_router(audit.router, prefix="/api", dependencies=[Depends(verify_api_key)])
app.include_router(documents.router, prefix="/api", dependencies=[Depends(verify_api_key)])


@app.get("/health")
async def health_check():
    """System health check -- shows status of all services."""
    settings = get_settings()
    health = {
        "status": "healthy",
        "version": "1.0.0",
        "environment": settings.app_env,
        "services": {
            "api": {"status": "up"},
            "postgresql": {"status": "up"},
            "neo4j": {"status": "up" if app.state.graph else "disconnected"},
            "opensearch": {"status": "up" if app.state.search else "disconnected"},
            "llm": {"model": settings.llm_model, "engine": "llama.cpp", "url": settings.llamacpp_url},
            "embeddings": {"model": settings.embedding_model, "url": settings.ollama_url},
        },
    }
    return health


@app.get("/")
async def root():
    return {
        "name": "PharmaOps Intelligence",
        "tagline": "AI-Powered Deviation, CAPA & GMP Audit Intelligence",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }


if __name__ == "__main__":
    import uvicorn
    settings = get_settings()
    uvicorn.run("main:app", host=settings.api_host, port=settings.api_port, reload=False)
