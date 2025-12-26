"""
Direct Qdrant verification and collection creation script
"""
import os
import logging
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import Distance, VectorParams

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def main():
    # Get Qdrant connection parameters from environment
    host = os.getenv("QDRANT_HOST", "localhost")
    port = int(os.getenv("QDRANT_PORT", 6333))
    api_key = os.getenv("QDRANT_API_KEY")

    logger.info(f"Connecting to Qdrant at {host}:{port}")

    # Connect to Qdrant
    try:
        if api_key:
            client = QdrantClient(url=host, port=port, api_key=api_key)
        else:
            client = QdrantClient(host=host, port=port)

        logger.info("✅ Successfully connected to Qdrant")
    except Exception as e:
        logger.error(f"❌ Failed to connect to Qdrant: {e}")
        return

    # Define collection name
    collection_name = "textbook_chunks"

    # Check if collection exists
    try:
        collection_info = client.get_collection(collection_name=collection_name)
        logger.info(f"✅ Collection '{collection_name}' exists with {collection_info.points_count} points")
        return
    except Exception as e:
        logger.info(f"❌ Collection '{collection_name}' does not exist: {e}")

    # Create collection
    logger.info(f"Creating collection '{collection_name}'...")
    try:
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=384,
                distance=Distance.COSINE
            )
        )

        # Create payload indexes
        client.create_payload_index(
            collection_name=collection_name,
            field_name="chapter_id",
            field_schema=models.PayloadSchemaType.KEYWORD
        )

        client.create_payload_index(
            collection_name=collection_name,
            field_name="module_id",
            field_schema=models.PayloadSchemaType.KEYWORD
        )

        logger.info(f"✅ Collection '{collection_name}' created successfully")

        # Verify creation
        collection_info = client.get_collection(collection_name=collection_name)
        logger.info(f"✅ Verified: Collection '{collection_name}' exists with {collection_info.points_count} points")

    except Exception as e:
        logger.error(f"❌ Failed to create collection: {e}")

if __name__ == "__main__":
    main()