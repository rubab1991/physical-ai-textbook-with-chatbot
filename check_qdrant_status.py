"""
Check Qdrant status and connection
"""
import os
import logging
from qdrant_client import QdrantClient

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def main():
    # Get Qdrant connection parameters
    host = os.getenv("QDRANT_HOST", "localhost")
    port = int(os.getenv("QDRANT_PORT", 6333))
    api_key = os.getenv("QDRANT_API_KEY")

    logger.info(f"Attempting to connect to Qdrant at {host}:{port}")
    logger.info(f"API Key set: {'Yes' if api_key else 'No'}")

    # Try different connection methods
    clients_to_try = []

    # Method 1: With environment variables
    if api_key:
        clients_to_try.append(("With API Key", QdrantClient(url=host, port=port, api_key=api_key)))

    # Method 2: Without API Key
    clients_to_try.append(("Without API Key", QdrantClient(host=host, port=port)))

    # Method 3: Default connection
    clients_to_try.append(("Default (localhost:6333)", QdrantClient(host="localhost", port=6333)))

    for method_name, client in clients_to_try:
        try:
            logger.info(f"Trying connection method: {method_name}")

            # Try to get collections list to verify connection
            collections = client.get_collections()
            logger.info(f"✅ Connected successfully using {method_name}")
            logger.info(f"Available collections: {[col.name for col in collections.collections]}")

            # Check specifically for textbook_chunks
            collection_names = [col.name for col in collections.collections]
            if "textbook_chunks" in collection_names:
                logger.info("✅ 'textbook_chunks' collection found!")
                # Get collection info
                collection_info = client.get_collection("textbook_chunks")
                logger.info(f"Collection points count: {collection_info.points_count}")
            else:
                logger.info("❌ 'textbook_chunks' collection NOT found")

            # Return if successful
            return client

        except Exception as e:
            logger.error(f"❌ Failed to connect using {method_name}: {e}")
            continue

    logger.error("❌ Failed to connect to Qdrant using all methods")
    return None

if __name__ == "__main__":
    main()