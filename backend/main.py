"""
AegisQL — FastAPI Application Entry Point.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.api.routes import router
from backend.schema.extractor import extract_schema
from backend.seed_db import seed

# ── Logging ────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(name)-24s │ %(levelname)-7s │ %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("aegisql")


# ── Lifespan ───────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    db_path = Path(settings.database_path)

    # Auto-seed if DB doesn't exist
    if not db_path.exists():
        logger.info("Database not found. Seeding...")
        seed(db_path)
        logger.info("Database seeded successfully.")

    # Validate schema can be read
    schema = extract_schema(db_path)
    logger.info(
        "Schema loaded: %d tables (%s)",
        len(schema),
        ", ".join(schema.keys()),
    )

    if not settings.gemini_api_key:
        logger.warning(
            "GEMINI_API_KEY not set. LLM calls will fail. "
            "Set it in backend/.env or as an environment variable."
        )

    yield  # App runs here

    logger.info("AegisQL shutting down.")


# ── App ────────────────────────────────────────────────────────────────

app = FastAPI(
    title="AegisQL — Trustworthy AI Data Analyst",
    description="Converts natural language to validated SQL, executes safely, and generates scored insights.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(router)


@app.get("/")
async def root():
    return {"name": "AegisQL", "status": "operational"}
