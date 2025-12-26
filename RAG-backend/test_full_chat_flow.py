"""
Test script to test the full chat functionality
"""
import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.qdrant_config import qdrant_config
from services.chunking_service import get_chunker_service

def test_full_chat_flow():
    print("Testing full chat flow...")

    # Initialize Qdrant client and collection
    qdrant_client = qdrant_config.get_client()
    collection_name = qdrant_config.get_collection_name()

    print(f"Qdrant client initialized")
    print(f"Collection name: {collection_name}")

    # Get chunker service
    chunker = get_chunker_service(qdrant_client, collection_name)
    print("Chunker service initialized")

    # Test search
    test_query = "What is Physical AI and Humanoid Robotics?"
    print(f"Searching for: '{test_query}'")

    try:
        search_results = chunker.search_chunks(test_query, limit=5)
        print(f"Search completed successfully")
        print(f"Found {len(search_results)} results from search")

        if search_results:
            print("Processing search results...")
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

            # Create context for the LLM
            context = "\n\n".join(context_parts)
            print(f"Context length: {len(context)} characters")
            print(f"Number of sources: {len(sources)}")
            print(f"First source preview: {sources[0]['content_preview'][:100]}...")

            # Calculate confidence based on the number of sources and their relevance scores
            avg_relevance = sum(src["relevance_score"] for src in sources) / len(sources) if sources else 0.0
            confidence = min(avg_relevance, 1.0)  # Cap at 1.0
            print(f"Average relevance score: {avg_relevance:.4f}")
            print(f"Confidence: {confidence:.4f}")

            print("\nSUCCESS: Full chat flow test completed successfully!")
            print(f"Would return a response with {len(sources)} sources and confidence {confidence:.4f}")
        else:
            print("No search results found")

    except Exception as e:
        print(f"Full chat flow failed with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_full_chat_flow()