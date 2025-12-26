"""
Direct Qdrant collection creator with explicit configuration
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
    # Use explicit connection parameters
    host = os.getenv("QDRANT_HOST", "localhost")
    port = int(os.getenv("QDRANT_PORT", 6333))
    api_key = os.getenv("QDRANT_API_KEY")

    # Try to get collection name from environment or default
    collection_name = os.getenv("QDRANT_COLLECTION_NAME", "textbook_chunks")

    logger.info(f"Connecting to Qdrant at {host}:{port}, collection: {collection_name}")

    # Connect to Qdrant
    try:
        if api_key:
            client = QdrantClient(
                url=host,
                port=port,
                api_key=api_key,
                prefer_grpc=True
            )
        else:
            client = QdrantClient(
                host=host,
                port=port
            )

        logger.info("✅ Successfully connected to Qdrant")
    except Exception as e:
        logger.error(f"❌ Failed to connect to Qdrant: {e}")
        # Try default connection
        try:
            client = QdrantClient(host="localhost", port=6333)
            logger.info("✅ Connected to Qdrant at localhost:6333")
        except Exception as e2:
            logger.error(f"❌ Failed to connect to default Qdrant: {e2}")
            return

    # Check if collection exists
    try:
        collection_info = client.get_collection(collection_name=collection_name)
        logger.info(f"✅ Collection '{collection_name}' exists with {collection_info.points_count} points")

        # Check if it has the right configuration
        logger.info(f"Vector config: {collection_info.config.params}")
        logger.info(f"Indexed payload fields: {collection_info.payload_schema}")

        return
    except Exception as e:
        logger.info(f"❌ Collection '{collection_name}' does not exist: {e}")

    # Create collection with explicit configuration
    logger.info(f"Creating collection '{collection_name}' with explicit configuration...")
    try:
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=384,  # Explicitly set to 384 for all-MiniLM-L6-v2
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

        logger.info(f"✅ Collection '{collection_name}' created successfully with proper configuration")

        # Verify creation
        collection_info = client.get_collection(collection_name=collection_name)
        logger.info(f"✅ Verified: Collection '{collection_name}' exists with {collection_info.points_count} points")
        logger.info(f"Vector config: {collection_info.config.params}")
        logger.info(f"Indexed payload fields: {collection_info.payload_schema}")

    except Exception as e:
        logger.error(f"❌ Failed to create collection: {e}")
        logger.error("This might be due to the collection already existing with different parameters")

if __name__ == "__main__":
    main()