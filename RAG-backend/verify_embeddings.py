"""
Script to verify that embeddings have been properly loaded into Qdrant
"""
import os
from dotenv import load_dotenv
from config.qdrant_config import qdrant_config
from qdrant_client.http import models

# Load environment variables
load_dotenv()

def verify_embeddings():
    print("🔍 Verifying Qdrant embeddings...")

    try:
        # Get the client and collection name
        client = qdrant_config.get_client()
        collection_name = qdrant_config.get_collection_name()

        print(f"Using collection: '{collection_name}'")

        # Check if collection exists and get info
        try:
            collection_info = client.get_collection(collection_name=collection_name)
            print(f"✅ Collection '{collection_name}' exists")
            print(f"📊 Points count: {collection_info.points_count}")
            print(f"📦 Vector size: {collection_info.config.params.vectors.size}")
            print(f"📏 Distance: {collection_info.config.params.vectors.distance}")
        except Exception as e:
            print(f"❌ Collection '{collection_name}' does not exist: {e}")
            return False

        # Sample a few points to verify content
        if collection_info.points_count > 0:
            print("\n📋 Sample points from collection:")
            try:
                # Get a few points to verify they contain textbook content
                points = client.scroll(
                    collection_name=collection_name,
                    limit=3,
                    with_payload=True,
                    with_vectors=False
                )

                for i, (point, _) in enumerate(points[0]):
                    payload = point.payload
                    print(f"\nPoint {i+1}:")
                    print(f"  ID: {point.id}")
                    print(f"  Chapter ID: {payload.get('chapter_id', 'N/A')}")
                    print(f"  Module ID: {payload.get('module_id', 'N/A')}")
                    print(f"  Content preview: {payload.get('content', '')[:100]}...")
            except Exception as e:
                print(f"⚠️ Could not retrieve sample points: {e}")
        else:
            print("⚠️ Collection is empty - no embeddings have been loaded")
            return False

        print("\n✅ Verification completed successfully!")
        return True

    except Exception as e:
        print(f"❌ Verification failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    verify_embeddings()