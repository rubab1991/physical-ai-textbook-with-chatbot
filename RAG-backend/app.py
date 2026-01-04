from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

class MessageRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class MessageResponse(BaseModel):
    response: str
    sources: Optional[List[dict]] = []

# Import Qdrant configuration and services
from config.qdrant_config import qdrant_config
from services.chunking_service import get_chunker_service

def retrieve_relevant_documents_from_qdrant(query: str, top_k: int = 5):
    """Retrieve relevant documents using Qdrant vector database"""
    try:
        logger.info(f"Starting Qdrant search for query: '{query[:50]}...'")

        # Get the chunker service
        qdrant_client = qdrant_config.get_client()
        collection_name = qdrant_config.get_collection_name()
        chunker_service = get_chunker_service(qdrant_client, collection_name)

        # Check if collection exists and has content
        collection_info = qdrant_config.get_collection_info()
        if collection_info:
            logger.info(f"Collection '{collection_info['name']}' has {collection_info['vectors_count']} vectors")
            if collection_info['vectors_count'] == 0:
                logger.warning("Qdrant collection exists but is empty - no textbook content ingested")
                return []
        else:
            logger.error("Could not get collection info from Qdrant")
            return []

        # Search in Qdrant
        search_results = chunker_service.search_chunks(query, limit=top_k)

        logger.info(f"Qdrant search returned {len(search_results)} results")

        # Format results to match the expected format
        formatted_results = []
        for result in search_results:
            formatted_result = {
                "chapter_id": result.get("chapter_id", ""),
                "relevance_score": result.get("relevance_score", 0.0),
                "content_preview": result.get("content", "")[:200] + "..." if len(result.get("content", "")) > 200 else result.get("content", ""),
                "id": result.get("id", ""),
                "module_id": result.get("module_id", ""),
                "content": result.get("content", "")
            }
            formatted_results.append(formatted_result)

        # Log retrieved results
        for i, result in enumerate(formatted_results):
            logger.info(f"Retrieved result {i+1}: Chapter={result['chapter_id']}, Score={result['relevance_score']:.3f}")
            logger.info(f"Content preview: {result['content_preview']}")

        return formatted_results

    except Exception as e:
        logger.error(f"Error retrieving documents from Qdrant: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return []

from ingestion_pipeline import initialize_textbook_content

@app.on_event("startup")
async def startup_event():
    """Initialize Qdrant and ingest textbook content when the app starts"""
    logger.info("=== Qdrant-based Application startup initiated ===")

    try:
        # Ensure Qdrant collection exists
        logger.info("Step 1: Connecting to Qdrant Cloud and creating collection...")
        qdrant_config.create_collection()
        logger.info("✅ Qdrant collection ready")

        # Initialize textbook content in Qdrant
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

        logger.info("✅ Qdrant-based application startup completed successfully!")

    except Exception as e:
        logger.error(f"💥 CRITICAL: Startup failed completely: {e}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
        raise e

@app.post("/api/chat")
async def chat_endpoint(request: MessageRequest):
    """Handle chat requests with Qdrant-based RAG"""
    try:
        logger.info(f"Received query: {request.message}")

        # Retrieve relevant documents from Qdrant
        retrieved_docs = retrieve_relevant_documents_from_qdrant(request.message, top_k=5)
        logger.info(f"Retrieved {len(retrieved_docs)} documents from Qdrant")

        if not retrieved_docs:
            # Check if the collection exists but is empty
            collection_info = qdrant_config.get_collection_info()
            if collection_info and collection_info['vectors_count'] == 0:
                response_text = "The knowledge base is set up but no textbook content has been ingested yet. Please check the ingestion process."
            else:
                response_text = "I couldn't find specific information about that topic in the textbook. Please try rephrasing your question or ask about concepts related to Physical AI, ROS, simulation, AI integration, or Vision-Language-Action systems."

            response = MessageResponse(
                response=response_text,
                sources=[]
            )
        else:
            # Create context from retrieved documents
            context_parts = []
            for doc in retrieved_docs:
                content = doc.get("content", "")
                if content:  # Only add documents with actual content
                    context_parts.append(f"Chapter: {doc.get('chapter_id', 'Unknown')}\nContent: {content}")

            if not context_parts:
                response_text = "Retrieved documents but they appear to have no content. Please check the knowledge base."
                response = MessageResponse(
                    response=response_text,
                    sources=[]
                )
            else:
                context = "\n\n".join(context_parts)

                # Generate response using the context
                # In a real implementation, you would use an LLM here
                # For this example, we'll create a more helpful response based on the context
                response_text = f"Based on the textbook content:\n\n{context}\n\nIs there anything specific about this topic you'd like to explore further?"

                response = MessageResponse(
                    response=response_text,
                    sources=retrieved_docs
                )

        logger.info(f"Response generated with {len(retrieved_docs)} sources")
        return response

    except Exception as e:
        logger.error(f"Error processing chat request: {str(e)}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    collection_info = qdrant_config.get_collection_info()
    return {
        "status": "healthy",
        "qdrant_collection": qdrant_config.get_collection_name(),
        "vectors_count": collection_info['vectors_count'] if collection_info else 0,
        "qdrant_connected": True
    }

@app.get("/debug/stats")
async def debug_stats():
    """Debug endpoint to check Qdrant stats"""
    collection_info = qdrant_config.get_collection_info()
    return {
        "qdrant_collection": qdrant_config.get_collection_name(),
        "vectors_count": collection_info['vectors_count'] if collection_info else 0,
        "vector_size": collection_info['vector_size'] if collection_info else 0,
        "distance_metric": collection_info['distance'] if collection_info else 'unknown',
        "qdrant_connected": True
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 7860)))