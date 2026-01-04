from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import logging
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# -----------------------------
# IMPORT API ROUTES
# -----------------------------
from api.chat import router as chat_router
from api.auth import router as auth_router
from api.chapters import router as chapters_router
from api.user import router as user_router

# -----------------------------
# IMPORT QDRANT CONFIG + INGESTION
# -----------------------------
from config.qdrant_config import qdrant_config
from ingestion_pipeline import initialize_textbook_content

# -----------------------------
# LOGGING
# -----------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# -----------------------------
# FASTAPI APP
# -----------------------------
app = FastAPI(
    title="Physical AI & Humanoid Robotics Textbook RAG API",
    description="API for the Physical AI & Humanoid Robotics Textbook with RAG capabilities",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# -----------------------------
# CORS
# -----------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# ROUTERS
# -----------------------------
app.include_router(chat_router, prefix="/api", tags=["chat"])
app.include_router(auth_router, prefix="/api", tags=["authentication"])
app.include_router(chapters_router, prefix="/api", tags=["chapters"])
app.include_router(user_router, prefix="/api", tags=["user"])

# -----------------------------
# ROOT
# -----------------------------
@app.get("/")
async def root():
    return {
        "message": "Welcome to the Physical AI & Humanoid Robotics Textbook RAG API",
        "version": "1.0.0",
        "documentation": "/docs"
    }

# -----------------------------
# STARTUP EVENT (IMPORTANT)
# -----------------------------
@app.on_event("startup")
async def startup_event():
    """
    1. Connect to Qdrant Cloud
    2. Ensure `textbook_chunks` collection exists
    3. Ingest textbook data from docs/chapters/
    """
    logger.info("=== Application startup initiated ===")
    logger.info("Starting Qdrant connection and textbook content ingestion...")

    try:
        # ✅ STEP 1: Ensure Qdrant collection exists
        logger.info("Step 1: Connecting to Qdrant Cloud and creating collection...")
        try:
            qdrant_config.create_collection()
            logger.info("✅ Qdrant collection ready")
        except Exception as e:
            logger.error(f"❌ Qdrant collection creation failed: {e}")
            raise e

        # ✅ STEP 2: Ingest textbook content (CRITICAL STEP)
        logger.info("Step 2: Starting textbook content ingestion...")
        try:
            initialize_textbook_content()
            logger.info("✅ Textbook content ingestion completed successfully!")

            # Verify that content was actually ingested
            collection_info = qdrant_config.get_collection_info()
            if collection_info:
                logger.info(f"📊 Collection verification: {collection_info['vectors_count']} vectors in '{collection_info['name']}' collection")
                if collection_info['vectors_count'] == 0:
                    logger.warning("⚠️ WARNING: Collection exists but has 0 vectors - ingestion may have failed silently")
                else:
                    logger.info(f"🎉 SUCCESS: {collection_info['vectors_count']} textbook chunks are available for RAG!")
            else:
                logger.error("❌ Could not verify collection status after ingestion")

        except Exception as e:
            logger.error(f"❌ Textbook content ingestion failed: {e}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            # Don't raise the exception here as we want the app to start anyway
            logger.warning("⚠️ Continuing startup despite ingestion failure - API will respond with fallbacks")

        logger.info("✅ Application startup completed successfully!")

    except Exception as e:
        logger.error(f"💥 CRITICAL: Startup failed completely: {e}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
        raise e

# -----------------------------
# HEALTH CHECK
# -----------------------------
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "RAG API",
        "collection": qdrant_config.get_collection_name()
    }

# -----------------------------
# MAIN
# -----------------------------
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
