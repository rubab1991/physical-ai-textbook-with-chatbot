from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import logging
from config.qdrant_config import qdrant_config
from services.chunking_service import get_chunker_service
import uuid
import asyncio
import httpx
import os
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

router = APIRouter()

# Initialize logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize services
qdrant_client = qdrant_config.get_client()
collection_name = qdrant_config.get_collection_name()

# Initialize chunker service (will be initialized when needed)
def get_chunker():
    """Get or create the chunker service instance"""
    return get_chunker_service(qdrant_client, collection_name)

# Load environment variables
load_dotenv()

# Initialize OpenRouter configuration
openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
openrouter_base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
openrouter_model = os.getenv("OPENROUTER_MODEL", "mistralai/devstral-2512:free")

if not openrouter_api_key:
    logger.warning("OPENROUTER_API_KEY not found in environment variables.")

# Initialize SentenceTransformer model for encoding questions
try:
    sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
    logger.info("SentenceTransformer model 'all-MiniLM-L6-v2' loaded successfully")
except Exception as e:
    logger.error(f"Failed to load SentenceTransformer model: {e}")
    raise

# Request models
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None

class ChunkMetadata(BaseModel):
    chapter_id: str
    relevance_score: float
    content_preview: str

class ChatResponse(BaseModel):
    response: str
    session_id: str
    sources: List[ChunkMetadata] = []
    confidence: float = 1.0

@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Chat endpoint that processes user messages and returns relevant responses
    based on the textbook content using RAG (Retrieval Augmented Generation)
    """
    # Log the incoming request
    logger.info(f"Received chat request: {request.message[:50]}...")

    # Generate a session ID if none provided
    session_id = request.session_id or str(uuid.uuid4())

    try:
        logger.info(f"Starting RAG process for query: '{request.message}'")

        # Get the chunker service instance
        chunker = get_chunker()
        logger.info(f"Chunker service initialized for collection: {collection_name}")

        # Get collection info for debugging
        try:
            collection_info = qdrant_client.get_collection(collection_name=collection_name)
            logger.info(f"Qdrant collection count on startup: {collection_info.points_count} points in '{collection_name}'")
        except Exception as e:
            logger.error(f"Could not get collection info: {e}")

        # Encode the question using SentenceTransformer
        logger.info("Encoding query with SentenceTransformer...")
        query_embedding = sentence_model.encode([request.message]).tolist()[0]
        logger.info(f"Query encoded successfully, embedding length: {len(query_embedding)}")

        # Search for top 5 most relevant textbook chunks from Qdrant collection
        logger.info("Searching for relevant chunks in Qdrant...")
        search_results = chunker.search_chunks(request.message, limit=5)

        # Log number of vectors returned per search query
        logger.info(f"Number of vectors returned per search query: {len(search_results)}")
        if search_results:
            for i, result in enumerate(search_results):
                logger.info(f"Chunk {i+1} - ID: {result['id']}, Chapter: {result['chapter_id']}, Relevance Score: {result['relevance_score']:.4f}")
                logger.info(f"Chunk {i+1} content preview: {result['content'][:100]}...")

                # Log payload keys of retrieved points
                # In the chunker service, the result should have content, chapter_id, etc. as dictionary keys
                logger.info(f"Chunk {i+1} available keys: {list(result.keys()) if isinstance(result, dict) else 'N/A'}")
        else:
            logger.warning("No relevant chunks found in Qdrant collection")
            # Debug: let's see if there are any points in the collection at all
            try:
                all_points = qdrant_client.scroll(
                    collection_name=collection_name,
                    limit=5
                )
                points_list, next_page = all_points
                logger.info(f"Sample points in collection: {len(points_list) if points_list else 0}")
                if points_list:
                    sample_point = points_list[0]
                    logger.info(f"Sample point ID: {sample_point.id}")
                    if hasattr(sample_point, 'payload'):
                        logger.info(f"Sample point payload keys: {list(sample_point.payload.keys()) if hasattr(sample_point, 'payload') else 'N/A'}")
                        logger.info(f"Sample content: {str(sample_point.payload.get('content', 'N/A'))[:100]}...")
                    else:
                        logger.info(f"Sample point structure: {type(sample_point)}")
            except Exception as e:
                logger.error(f"Could not fetch sample points for debugging: {e}")

        # If no relevant chunks found, return a polite fallback message
        if not search_results:
            logger.info("Returning fallback message - no relevant chunks found")
            return ChatResponse(
                response="I couldn't find specific information about that topic in the textbook. Please try rephrasing your question or ask about concepts related to Physical AI, ROS, simulation, AI integration, or Vision-Language-Action systems.",
                session_id=session_id,
                sources=[],
                confidence=0.0
            )

        # Construct context string by combining the content of the retrieved chunks
        logger.info("Constructing context from retrieved chunks...")
        context_parts = []
        sources = []

        for result in search_results:
            context_parts.append(result["content"])
            logger.debug(f"Added chunk content (length: {len(result['content'])}) to context")

            # Add source information (chapter_id, relevance_score, content_preview)
            chunk_metadata = ChunkMetadata(
                chapter_id=result["chapter_id"],
                relevance_score=result["relevance_score"],
                content_preview=result["content"][:100] + "..." if len(result["content"]) > 100 else result["content"]
            )
            sources.append(chunk_metadata)
            logger.debug(f"Added source metadata for chapter: {result['chapter_id']}")

        # Create context for the LLM
        context = "\n\n".join(context_parts)
        logger.info(f"Context constructed with total length: {len(context)} characters")
        logger.debug(f"Full context preview: {context[:500]}...")

        # Prepare the prompt for the OpenRouter LLM model
        system_prompt = """You are an AI assistant for the Physical AI & Humanoid Robotics textbook.
        Answer questions based on the provided textbook content.
        Be accurate, concise, and cite the relevant chapters when possible.
        If the information is not in the provided context, say so clearly."""

        user_prompt = f"""
        Context from textbook:
        {context}

        User question: {request.message}

        Please provide a helpful answer based on the context above:
        """

        # Calculate confidence based on the number of sources and their relevance scores
        avg_relevance = sum(src.relevance_score for src in sources) / len(sources) if sources else 0.0
        confidence = min(avg_relevance, 1.0)  # Cap at 1.0
        logger.info(f"Calculated confidence score: {confidence:.4f}")

        # Send the user question and context to the OpenRouter LLM model
        if openrouter_api_key:
            logger.info("Sending request to OpenRouter API...")
            try:
                # Prepare the OpenRouter API request
                headers = {
                    "Authorization": f"Bearer {openrouter_api_key}",
                    "Content-Type": "application/json"
                }

                payload = {
                    "model": openrouter_model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "temperature": 0.3,  # Lower temperature for more factual responses
                    "max_tokens": 500
                }

                # Log request payload sent to OpenRouter
                logger.info(f"OpenRouter request payload: {payload}")

                # Make the API call to OpenRouter
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.post(
                        f"{openrouter_base_url}/chat/completions",
                        headers=headers,
                        json=payload
                    )

                logger.info(f"OpenRouter API response status: {response.status_code}")

                if response.status_code == 200:
                    response_data = response.json()
                    logger.info(f"OpenRouter response data: {response_data}")

                    llm_response = response_data["choices"][0]["message"]["content"]
                    logger.info(f"LLM response received (length: {len(llm_response)})")
                    logger.info(f"LLM response content: {llm_response[:200]}...")

                    return ChatResponse(
                        response=llm_response,
                        session_id=session_id,
                        sources=sources,
                        confidence=confidence
                    )
                else:
                    logger.error(f"OpenRouter API call failed with status {response.status_code}: {response.text}")
                    # Fall through to the fallback response below
            except httpx.TimeoutException:
                logger.error("OpenRouter API call timed out")
            except httpx.RequestError as e:
                logger.error(f"OpenRouter API request error: {e}")
            except KeyError as e:
                logger.error(f"OpenRouter API response parsing error - missing key {e}: {response.text if 'response' in locals() else 'No response'}")
            except Exception as e:
                logger.error(f"Unexpected error during OpenRouter API call: {e}")
                import traceback
                logger.error(f"Traceback: {traceback.format_exc()}")
        else:
            logger.warning("OpenRouter API key not available, using fallback response")

        # Fallback: return a response based on the context we found
        logger.info("Using fallback response with retrieved context")
        response_text = f"Based on the textbook content, here's what I found:\n\n{context}\n\nThis is the relevant information from the textbook chapters. For a more detailed answer, you might want to check the specific chapters mentioned in the sources."

        return ChatResponse(
            response=response_text,
            session_id=session_id,
            sources=sources,
            confidence=confidence
        )

    except Exception as e:
        logger.error(f"Error processing chat request: {str(e)}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")

        # Return a safe fallback response
        return ChatResponse(
            response="I encountered an issue processing your request. Please try again or ask about a different topic related to the textbook content.",
            session_id=session_id,
            sources=[],
            confidence=0.0
        )

# Additional endpoints can be added here as needed