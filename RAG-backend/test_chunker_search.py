"""
Test script to directly test the chunker search functionality
"""
import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.qdrant_config import qdrant_config
from services.chunking_service import get_chunker_service

def test_chunker_search():
    print("Testing chunker search functionality...")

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
        results = chunker.search_chunks(test_query, limit=5)
        print(f"Search completed successfully")
        print(f"Found {len(results)} results")

        for i, result in enumerate(results):
            print(f"\nResult {i+1}:")
            print(f"  ID: {result['id']}")
            print(f"  Chapter: {result['chapter_id']}")
            print(f"  Relevance: {result['relevance_score']:.4f}")
            print(f"  Content preview: {result['content'][:100]}...")

    except Exception as e:
        print(f"Search failed with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_chunker_search()