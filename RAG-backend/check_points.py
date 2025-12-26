"""
Simple script to check if points exist in the Qdrant collection
"""
import os
from dotenv import load_dotenv
from qdrant_client import QdrantClient

# Load environment variables
load_dotenv()

# Get Qdrant configuration from environment
qdrant_url = os.getenv("QDRANT_URL")
qdrant_api_key = os.getenv("QDRANT_API_KEY")
collection_name = os.getenv("QDRANT_COLLECTION_NAME", "textbook_chunks")

print(f"Qdrant URL: {qdrant_url}")
print(f"Collection name: {collection_name}")

# Initialize Qdrant client
client = QdrantClient(
    url=qdrant_url,
    api_key=qdrant_api_key
)

try:
    # Try to get collection info (this might fail due to API compatibility)
    collection_info = client.get_collection(collection_name)
    print(f"Collection '{collection_name}' exists")
    print(f"Points count: {collection_info.points_count}")
    print(f"Vector size: {collection_info.config.params.vectors.size}")
    print(f"Distance: {collection_info.config.params.vectors.distance}")
except Exception as e:
    print(f"Could not get detailed collection info due to API compatibility: {e}")

    # Alternative way to count points using scroll
    try:
        # Count points by scrolling through them (in batches)
        offset = 0
        batch_size = 100
        points_count = 0

        while True:
            response = client.scroll(
                collection_name=collection_name,
                offset=offset,
                limit=batch_size,
                with_payload=False,
                with_vectors=False
            )
            batch_points, next_page = response
            points_count += len(batch_points)

            if not next_page:
                break

            offset = next_page
            if len(batch_points) < batch_size:  # Last batch
                break

        print(f"Alternative count: Collection '{collection_name}' has {points_count} points")

        # Sample a few points to verify they exist
        if points_count > 0:
            print("\n--- Sample Points ---")
            sample_response = client.scroll(
                collection_name=collection_name,
                limit=3,
                with_payload=True,
                with_vectors=False
            )

            sample_points, _ = sample_response
            for i, point in enumerate(sample_points):
                print(f"Point {i+1}:")
                print(f"  ID: {point.id}")
                print(f"  Payload keys: {list(point.payload.keys()) if point.payload else 'None'}")
                if 'content' in point.payload:
                    content_preview = point.payload['content'][:100] + "..." if len(point.payload['content']) > 100 else point.payload['content']
                    print(f"  Content preview: {content_preview}")
                print()

    except Exception as scroll_error:
        print(f"Could not count points using scroll: {scroll_error}")

print("\n✅ Check completed")