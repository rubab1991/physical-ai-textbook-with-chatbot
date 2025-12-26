"""
Configuration for Qdrant vector database (CLOUD SAFE)
"""
import os
import logging
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import Distance, VectorParams

logger = logging.getLogger(__name__)

class QdrantConfig:
    def __init__(self):
        # ✅ Cloud URL (NOT host/port)
        self.url = os.getenv("QDRANT_URL")
        self.api_key = os.getenv("QDRANT_API_KEY")
        collection_name_raw = os.getenv("QDRANT_COLLECTION_NAME", "textbook_chunks")
        # Remove quotes if they exist around the collection name
        self.collection_name = collection_name_raw.strip('"\'')

        if not self.url or not self.api_key:
            raise ValueError("QDRANT_URL or QDRANT_API_KEY is missing")

        self.vector_size = int(os.getenv("VECTOR_SIZE", 384))
        self.distance_metric = Distance.COSINE

        self.client = self.initialize_client()

    def initialize_client(self) -> QdrantClient:
        try:
            client = QdrantClient(
                url=self.url,
                api_key=self.api_key
            )
            logger.info("✅ Connected to Qdrant Cloud")
            return client
        except Exception as e:
            logger.error(f"❌ Qdrant connection failed: {e}")
            raise

    def create_collection(self):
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

            self.client.create_payload_index(
                collection_name=self.collection_name,
                field_name="chapter_id",
                field_schema=models.PayloadSchemaType.KEYWORD
            )

            logger.info(f"✅ Collection '{self.collection_name}' created in Qdrant Cloud")
        else:
            logger.info(f"ℹ️ Collection '{self.collection_name}' already exists")

    def get_client(self):
        return self.client

    def get_collection_name(self):
        return self.collection_name


# Singleton
qdrant_config = QdrantConfig()
