"""
Test script to simulate the exact flow of the chat endpoint
"""
import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.qdrant_config import qdrant_config
from services.chunking_service import get_chunker_service
import uuid
import logging

# Set up logging to see what happens
logging.basicConfig(level=logging.DEBUG)

def get_chunker():
    """Get or create the chunker service instance (same as in chat endpoint)"""
    qdrant_client = qdrant_config.get_client()
    collection_name = qdrant_config.get_collection_name()
    return get_chunker_service(qdrant_client, collection_name)

def simulate_chat_endpoint_flow():
    print("Simulating the exact flow of the chat endpoint...")

    request_message = "What is Physical AI and Humanoid Robotics?"
    session_id = str(uuid.uuid4())

    print(f"Request message: {request_message}")
    print(f"Session ID: {session_id}")

    try:
        print("Step 1: Get chunker service...")
        chunker = get_chunker()
        print("✓ Chunker service obtained")

        print("Step 2: Search for relevant content...")
        search_results = chunker.search_chunks(request_message, limit=5)
        print(f"✓ Search completed. Found {len(search_results)} results")

        if not search_results:
            print("No initial results found, trying broader search...")
            broader_search_results = chunker.search_chunks(request_message, limit=3)
            print(f"Broader search results: {len(broader_search_results)}")

            if broader_search_results:
                print("Processing broader search results...")
                # Format the retrieved content for context
                context_parts = []
                sources = []

                for result in broader_search_results:
                    context_parts.append(result["content"])

                    # Add source information
                    sources.append({
                        "chapter_id": result["chapter_id"],
                        "relevance_score": result["relevance_score"],
                        "content_preview": result["content"][:100] + "..." if len(result["content"]) > 100 else result["content"]
                    })

                context = "\n\n".join(context_parts)
                print(f"Context created with {len(context)} chars")
                print(f"Sources created: {len(sources)}")

                # Since no OpenAI API key, should go to fallback
                print("No OpenAI client, going to fallback response...")
                response_text = f"I found some related content in the textbook that might be helpful:\n\n{context}\n\nThe connection to your question might not be direct. Feel free to ask more specific questions about Physical AI, ROS, simulation, AI integration, or Vision-Language-Action systems."

                print(f"✓ Would return response with {len(sources)} sources")
                return {"response": response_text, "sources": sources, "confidence": 0.3}
            else:
                print("No broader results either, returning default message")
                return {"response": "I couldn't find specific information about that topic in the textbook. Please try rephrasing your question or ask about concepts related to Physical AI, ROS, simulation, AI integration, or Vision-Language-Action systems.", "sources": [], "confidence": 0.0}
        else:
            print("Initial search results found, processing them...")
            # This is the path that should be taken for our test query
            # Format the retrieved content for context
            context_parts = []
            sources = []

            for result in search_results:
                context_parts.append(result["content"])

                # Add source information
                sources.append({
                    "chapter_id": result["chapter_id"],
                    "relevance_score": result["relevance_score"],
                    "content_preview": result["content"][:100] + "..." if len(result["content"]) > 100 else result["content"]
                })

            context = "\n\n".join(context_parts)
            print(f"Context created with {len(context)} chars")
            print(f"Sources created: {len(sources)}")

            # Since no OpenAI API key, should go to fallback
            print("No OpenAI client, going to fallback response...")
            response_text = f"Based on the textbook content, here's what I found:\n\n{context}\n\nThis is the relevant information from the textbook chapters. For a more detailed answer, you might want to check the specific chapters mentioned in the sources."

            # Calculate confidence based on the number of sources and their relevance scores
            avg_relevance = sum(src["relevance_score"] for src in sources) / len(sources) if sources else 0.0
            confidence = min(avg_relevance, 1.0)  # Cap at 1.0

            print(f"Confidence calculated: {confidence}")
            print(f"✓ Would return response with {len(sources)} sources and confidence {confidence}")
            return {"response": response_text, "sources": sources, "confidence": confidence}

    except Exception as e:
        print(f"ERROR in simulated chat flow: {e}")
        import traceback
        traceback.print_exc()
        return {"response": "I encountered an issue processing your request. Please try again or ask about a different topic related to the textbook content.", "sources": [], "confidence": 0.0}

if __name__ == "__main__":
    result = simulate_chat_endpoint_flow()
    print("\nSimulated result:")
    print(f"Response preview: {result['response'][:100]}...")
    print(f"Sources: {len(result['sources'])}")
    print(f"Confidence: {result['confidence']}")