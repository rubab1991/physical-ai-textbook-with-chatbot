"""
Configuration for Qdrant vector database (CLOUD ONLY)
"""
import os
import logging
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import Distance, VectorParams

logger = logging.getLogger(__name__)

class QdrantConfig:
    def __init__(self):
        # ✅ Cloud URL (NOT host/port) - Force Qdrant Cloud connection
        self.url = os.getenv("QDRANT_URL")
        self.api_key = os.getenv("QDRANT_API_KEY")
        collection_name_raw = os.getenv("QDRANT_COLLECTION_NAME", "textbook_chunks")
        # Remove quotes if they exist around the collection name
        self.collection_name = collection_name_raw.strip('"\'')

        # Ensure we're using Qdrant Cloud - no fallback to in-memory
        if not self.url or not self.api_key:
            raise ValueError("QDRANT_URL and QDRANT_API_KEY are required for cloud connection")

        self.vector_size = int(os.getenv("VECTOR_SIZE", 384))
        self.distance_metric = Distance.COSINE

        self.client = self.initialize_client()

    def initialize_client(self) -> QdrantClient:
        try:
            client = QdrantClient(
                url=self.url,
                api_key=self.api_key,
                # Add timeout and compatibility settings for Hugging Face Spaces
                timeout=60  # Increased timeout for Hugging Face Spaces
            )
            logger.info(f"✅ Connected to Qdrant Cloud at {self.url}")
            return client
        except Exception as e:
            logger.error(f"❌ Qdrant connection failed: {e}")
            raise

    def create_collection(self):
        try:
            collections = self.client.get_collections().collections
            names = [c.name for c in collections]

            if self.collection_name not in names:
                logger.info(f"Creating collection: {self.collection_name}")

                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.vector_size,
                        distance=self.distance_metric
                    )
                )

                # Create payload indexes for better search performance
                self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name="chapter_id",
                    field_schema=models.PayloadSchemaType.KEYWORD
                )

                self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name="module_id",
                    field_schema=models.PayloadSchemaType.KEYWORD
                )

                logger.info(f"✅ Collection '{self.collection_name}' created in Qdrant Cloud with indexes")
            else:
                logger.info(f"ℹ️ Collection '{self.collection_name}' already exists")

                # Check if indexes exist and create them if they don't
                try:
                    # Try to create indexes - ignore if they already exist
                    try:
                        self.client.create_payload_index(
                            collection_name=self.collection_name,
                            field_name="chapter_id",
                            field_schema=models.PayloadSchemaType.KEYWORD
                        )
                        logger.info("✅ Created chapter_id index")
                    except:
                        logger.info("ℹ️ chapter_id index already exists")

                    try:
                        self.client.create_payload_index(
                            collection_name=self.collection_name,
                            field_name="module_id",
                            field_schema=models.PayloadSchemaType.KEYWORD
                        )
                        logger.info("✅ Created module_id index")
                    except:
                        logger.info("ℹ️ module_id index already exists")
                except Exception as idx_error:
                    logger.warning(f"⚠️ Could not create indexes: {idx_error}")

        except Exception as e:
            logger.error(f"❌ Collection creation failed: {e}")
            raise

    def get_client(self):
        return self.client

    def get_collection_name(self):
        return self.collection_name

    def get_collection_info(self):
        """Get collection information for verification"""
        try:
            collection_info = self.client.get_collection(collection_name=self.collection_name)
            return {
                "name": collection_info.config.params.collection_name,
                "vectors_count": collection_info.points_count,
                "vector_size": collection_info.config.params.vectors.size,
                "distance": collection_info.config.params.vectors.distance
            }
        except Exception as e:
            logger.error(f"❌ Could not get collection info: {e}")
            return None


# Singleton
qdrant_config = QdrantConfig()
