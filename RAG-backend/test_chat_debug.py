"""
Debug script to test the chunker service directly from within the chat endpoint context
"""
import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.qdrant_config import qdrant_config
from services.chunking_service import get_chunker_service
import logging

# Set up logging to see what happens
logging.basicConfig(level=logging.DEBUG)

def test_chunker_from_chat_context():
    print("Testing chunker service from chat context...")

    try:
        # Initialize Qdrant client and collection (same as in chat endpoint)
        qdrant_client = qdrant_config.get_client()
        collection_name = qdrant_config.get_collection_name()

        print(f"Qdrant client and collection initialized: {collection_name}")

        # Get chunker service (same as in chat endpoint)
        chunker = get_chunker_service(qdrant_client, collection_name)
        print("Chunker service retrieved successfully")

        # Test the search that would happen in chat endpoint
        test_message = "What is Physical AI and Humanoid Robotics?"
        print(f"Testing search for: '{test_message}'")

        search_results = chunker.search_chunks(test_message, limit=5)
        print(f"Search completed. Found {len(search_results)} results")

        if search_results:
            print("Processing results as would happen in chat endpoint...")
            # Format the retrieved content for context (same as in chat endpoint)
            context_parts = []
            sources = []

            for result in search_results:
                context_parts.append(result["content"])

                # Add source information (same as in chat endpoint)
                sources.append({
                    "chapter_id": result["chapter_id"],
                    "relevance_score": result["relevance_score"],
                    "content_preview": result["content"][:100] + "..." if len(result["content"]) > 100 else result["content"]
                })

            context = "\n\n".join(context_parts)
            print(f"Context created with {len(context)} characters")
            print(f"Sources created: {len(sources)}")

            # Calculate confidence (same as in chat endpoint)
            avg_relevance = sum(src["relevance_score"] for src in sources) / len(sources) if sources else 0.0
            confidence = min(avg_relevance, 1.0)
            print(f"Confidence calculated: {confidence}")

            print("SUCCESS: All steps that happen in the chat endpoint work correctly!")
            return True
        else:
            print("No results found from search")
            return False

    except Exception as e:
        print(f"ERROR in chunker service test: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_chunker_from_chat_context()