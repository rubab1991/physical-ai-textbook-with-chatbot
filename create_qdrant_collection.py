"""
Simple Qdrant Collection Creator

This script connects to a Qdrant instance and creates the textbook_chunks collection
with the required configuration.
"""
import os
import logging
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import Distance, VectorParams

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def connect_to_qdrant() -> QdrantClient:
    """
    Connect to Qdrant instance using environment variables
    """
    host = os.getenv("QDRANT_HOST", "localhost")
    port = int(os.getenv("QDRANT_PORT", 6333))
    api_key = os.getenv("QDRANT_API_KEY")

    logger.info(f"Connecting to Qdrant at {host}:{port}")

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

        logger.info("Successfully connected to Qdrant")
        return client
    except Exception as e:
        logger.error(f"Failed to connect to Qdrant: {e}")
        raise

def collection_exists(client: QdrantClient, collection_name: str) -> bool:
    """
    Check if a collection exists in Qdrant
    """
    try:
        client.get_collection(collection_name=collection_name)
        logger.info(f"Collection '{collection_name}' already exists")
        return True
    except Exception:
        logger.info(f"Collection '{collection_name}' does not exist")
        return False

def create_collection(client: QdrantClient, collection_name: str):
    """
    Create a Qdrant collection with specified parameters
    """
    logger.info(f"Creating collection '{collection_name}'...")

    client.create_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(
            size=384,  # Default for sentence-transformers/all-MiniLM-L6-v2
            distance=Distance.COSINE
        )
    )

    # Create payload index for chapter_id to improve filtering
    client.create_payload_index(
        collection_name=collection_name,
        field_name="chapter_id",
        field_schema=models.PayloadSchemaType.KEYWORD
    )

    # Create payload index for module_id to improve filtering
    client.create_payload_index(
        collection_name=collection_name,
        field_name="module_id",
        field_schema=models.PayloadSchemaType.KEYWORD
    )

    logger.info(f"Created collection '{collection_name}' with vector size 384 and indexes")

def main():
    """
    Main function to create the collection
    """
    logger.info("Starting Qdrant collection creation...")

    # Step 1: Connect to Qdrant
    try:
        client = connect_to_qdrant()
    except Exception as e:
        logger.error(f"Failed to connect to Qdrant: {e}")
        return

    collection_name = "textbook_chunks"

    # Step 2: Check if collection exists
    collection_exists_flag = collection_exists(client, collection_name)

    # Step 3: Create collection if it doesn't exist
    if not collection_exists_flag:
        create_collection(client, collection_name)
    else:
        logger.info(f"Collection '{collection_name}' already exists")

    logger.info("Qdrant collection creation completed!")

if __name__ == "__main__":
    main()