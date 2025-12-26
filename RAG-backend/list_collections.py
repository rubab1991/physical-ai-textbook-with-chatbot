import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from config.qdrant_config import qdrant_config

print("Connecting to Qdrant and listing collections...")
try:
    client = qdrant_config.get_client()
    collections = client.get_collections().collections
    print(f"Found {len(collections)} collections:")

    for collection in collections:
        info = client.get_collection(collection.name)
        print(f"- {collection.name} (Points: {info.points_count}, Vectors: {info.config.params.vectors.size})")

    print(f"\nTarget collection 'textbook_chunks' {'exists' if any(c.name == 'textbook_chunks' for c in collections) else 'does NOT exist'}")

except Exception as e:
    print(f"Error connecting to Qdrant: {e}")