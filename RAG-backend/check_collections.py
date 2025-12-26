"""
Script to check what collections exist in Qdrant and their contents
"""
import os
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.http import models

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

# List all collections
print("\n--- Available Collections ---")
collections = client.get_collections()
for collection in collections.collections:
    print(f"Collection: {collection.name}")
    try:
        info = client.get_collection(collection.name)
        print(f"  Points count: {info.points_count}")
        print(f"  Vector size: {info.config.params.vectors.size}")
        print(f"  Distance: {info.config.params.vectors.distance}")
    except Exception as e:
        print(f"  Error getting details: {e}")
    print()

# Check the specific collection we're interested in
print(f"\n--- Checking Collection: {collection_name} ---")
try:
    collection_info = client.get_collection(collection_name)
    print(f"Found collection: {collection_name}")
    print(f"Points count: {collection_info.points_count}")
    print(f"Vector size: {collection_info.config.params.vectors.size}")
    print(f"Distance: {collection_info.config.params.vectors.distance}")

    # Sample some points to see the structure
    if collection_info.points_count > 0:
        print("\n--- Sample Points ---")
        sample_size = min(3, collection_info.points_count)
        points = client.scroll(
            collection_name=collection_name,
            limit=sample_size,
            with_payload=True,
            with_vectors=False
        )

        for i, point in enumerate(points[0]):
            print(f"Point {i+1}:")
            print(f"  ID: {point.id}")
            print(f"  Payload keys: {list(point.payload.keys()) if point.payload else 'None'}")
            if 'content' in point.payload:
                content_preview = point.payload['content'][:100] + "..." if len(point.payload['content']) > 100 else point.payload['content']
                print(f"  Content preview: {content_preview}")
            print()

except Exception as e:
    print(f"Collection {collection_name} not found or error accessing it: {e}")

# Also try with the collection name we used in our verification script
alt_collection_name = "textbook_chunks"  # This is what our verification script used
if alt_collection_name != collection_name:
    print(f"\n--- Checking Alternative Collection: {alt_collection_name} ---")
    try:
        alt_collection_info = client.get_collection(alt_collection_name)
        print(f"Found collection: {alt_collection_name}")
        print(f"Points count: {alt_collection_info.points_count}")
        print(f"Vector size: {alt_collection_info.config.params.vectors.size}")
        print(f"Distance: {alt_collection_info.config.params.vectors.distance}")

        # Sample some points to see the structure
        if alt_collection_info.points_count > 0:
            print("\n--- Sample Points ---")
            sample_size = min(3, alt_collection_info.points_count)
            points = client.scroll(
                collection_name=alt_collection_name,
                limit=sample_size,
                with_payload=True,
                with_vectors=False
            )

            for i, point in enumerate(points[0]):
                print(f"Point {i+1}:")
                print(f"  ID: {point.id}")
                print(f"  Payload keys: {list(point.payload.keys()) if point.payload else 'None'}")
                if 'content' in point.payload:
                    content_preview = point.payload['content'][:100] + "..." if len(point.payload['content']) > 100 else point.payload['content']
                    print(f"  Content preview: {content_preview}")
                print()

    except Exception as e:
        print(f"Alternative collection {alt_collection_name} not found or error accessing it: {e}")