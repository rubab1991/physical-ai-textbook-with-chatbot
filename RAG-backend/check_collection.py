import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from config.qdrant_config import qdrant_config

print("Connecting to Qdrant and checking for 'textbook_chunks' collection...")
try:
    client = qdrant_config.get_client()

    # Try to get the specific collection to see if it exists
    try:
        collection_info = client.get_collection("textbook_chunks")
        print(f"Collection 'textbook_chunks' exists!")
        print(f"Points count: {collection_info.points_count}")
        print(f"Vector size: {collection_info.config.params.vectors.size}")
        print(f"Distance: {collection_info.config.params.vectors.distance}")
    except Exception as e:
        print(f"Collection 'textbook_chunks' does not exist: {e}")

    # List collections with a simpler approach
    try:
        collections_response = client.get_collections()
        collection_names = [c.name for c in collections_response.collections]
        print(f"\nAll collection names: {collection_names}")
    except Exception as e:
        print(f"Error listing collections: {e}")

except Exception as e:
    print(f"Error connecting to Qdrant: {e}")