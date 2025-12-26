"""
Script to deeply verify the Qdrant collection and search functionality
"""
import os
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import Distance, VectorParams
from services.chunking_service import get_chunker_service
from sentence_transformers import SentenceTransformer
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Manually get Qdrant config to avoid import issues
qdrant_url = os.getenv("QDRANT_URL")
qdrant_api_key = os.getenv("QDRANT_API_KEY")
collection_name = os.getenv("QDRANT_COLLECTION_NAME", "textbook_chunks").strip('"\'')
vector_size = int(os.getenv("VECTOR_SIZE", 384))

if not qdrant_url or not qdrant_api_key:
    raise ValueError("QDRANT_URL or QDRANT_API_KEY is missing")

# Initialize client directly
qdrant_client = QdrantClient(
    url=qdrant_url,
    api_key=qdrant_api_key
)

def deep_verify():
    print("Deep verification of Qdrant and search functionality...")

    try:
        print(f"Using collection: '{collection_name}'")

        # Check if collection exists and get info
        try:
            collection_info = qdrant_client.get_collection(collection_name=collection_name)
            print(f"Collection '{collection_name}' exists")
            print(f"Points count: {collection_info.points_count}")
            print(f"Vector size: {collection_info.config.params.vectors.size}")
            print(f"Distance: {collection_info.config.params.vectors.distance}")
        except Exception as e:
            print(f"Collection '{collection_name}' does not exist: {e}")
            return False

        if collection_info.points_count == 0:
            print("Collection is empty - no embeddings have been loaded")
            print("You need to run the ingestion process first!")
            return False

        # Sample a few points to verify content
        print("\nSample points from collection:")
        try:
            # Get a few points to verify they contain textbook content
            scroll_result = qdrant_client.scroll(
                collection_name=collection_name,
                limit=5,
                with_payload=True,
                with_vectors=False
            )

            points, _ = scroll_result
            for i, point in enumerate(points):
                payload = point.payload
                print(f"\nPoint {i+1}:")
                print(f"  ID: {point.id}")
                print(f"  Chapter ID: {payload.get('chapter_id', 'N/A')}")
                print(f"  Module ID: {payload.get('module_id', 'N/A')}")
                content = payload.get('content', '')
                print(f"  Content preview: {content[:100]}...")
                if len(content) > 100:
                    print(f"  Content length: {len(content)} characters")
        except Exception as e:
            print(f"Could not retrieve sample points: {e}")
            import traceback
            traceback.print_exc()
            return False

        # Test search functionality
        print(f"\nTesting search functionality...")

        # Initialize chunker service
        chunker = get_chunker_service(qdrant_client, collection_name)

        # Test search with a sample query
        test_query = "What is ROS?"
        print(f"Testing search with query: '{test_query}'")

        search_results = chunker.search_chunks(test_query, limit=5)
        print(f"Search returned {len(search_results)} results")

        for i, result in enumerate(search_results):
            print(f"  Result {i+1}:")
            print(f"    ID: {result['id']}")
            print(f"    Chapter: {result['chapter_id']}")
            print(f"    Relevance Score: {result['relevance_score']:.4f}")
            print(f"    Content preview: {result['content'][:100]}...")

        if len(search_results) == 0:
            print("No search results returned - there may be an issue with the embeddings or search")
            return False
        else:
            print("Search functionality appears to be working")

        print("\nDeep verification completed successfully!")
        return True

    except Exception as e:
        print(f"Deep verification failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = deep_verify()
    if not success:
        print("\nVerification failed. Please check the output above for details.")
    else:
        print("\nAll verifications passed!")