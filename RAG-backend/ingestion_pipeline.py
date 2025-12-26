"""
Startup ingestion pipeline for the Physical AI & Humanoid Robotics textbook
This script loads textbook content from local files and populates the Qdrant collection
"""
import os
import logging
from pathlib import Path
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import Distance, VectorParams
from config.qdrant_config import qdrant_config
from services.chunking_service import get_chunker_service

logger = logging.getLogger(__name__)

def initialize_textbook_content():
    """
    Initialize the Qdrant collection with textbook content from local files
    """
    logger.info("Starting textbook content initialization...")

    try:
        # Get Qdrant client and collection name
        qdrant_client = qdrant_config.get_client()
        collection_name = qdrant_config.get_collection_name()

        # Check if collection exists
        collection_exists = False
        try:
            collection_info = qdrant_client.get_collection(collection_name=collection_name)
            logger.info(f"Collection existence check: '{collection_name}' found with {collection_info.points_count} points.")
            current_point_count = collection_info.points_count
            collection_exists = True
        except Exception as e:
            logger.info(f"Collection existence check: '{collection_name}' not found. Error: {str(e)}")
            current_point_count = 0
            collection_exists = False

        # Create collection if it doesn't exist
        if not collection_exists:
            logger.info(f"Creating collection '{collection_name}'...")
            qdrant_client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=384,  # Default for sentence-transformers/all-MiniLM-L6-v2
                    distance=Distance.COSINE
                )
            )

            # Create payload index for chapter_id to improve filtering
            qdrant_client.create_payload_index(
                collection_name=collection_name,
                field_name="chapter_id",
                field_schema=models.PayloadSchemaType.KEYWORD
            )

            # Create payload index for module_id to improve filtering
            qdrant_client.create_payload_index(
                collection_name=collection_name,
                field_name="module_id",
                field_schema=models.PayloadSchemaType.KEYWORD
            )

            logger.info(f"Created collection '{collection_name}' with vector size 384 and indexes")
        else:
            logger.info(f"Collection '{collection_name}' already exists with {current_point_count} points.")

            # Check if indexes exist and create them if they don't
            try:
                # Try to create indexes - ignore if they already exist
                try:
                    qdrant_client.create_payload_index(
                        collection_name=collection_name,
                        field_name="chapter_id",
                        field_schema=models.PayloadSchemaType.KEYWORD
                    )
                    logger.info("Created chapter_id index")
                except:
                    logger.info("chapter_id index already exists")

                try:
                    qdrant_client.create_payload_index(
                        collection_name=collection_name,
                        field_name="module_id",
                        field_schema=models.PayloadSchemaType.KEYWORD
                    )
                    logger.info("Created module_id index")
                except:
                    logger.info("module_id index already exists")
            except Exception as idx_error:
                logger.warning(f"Could not create indexes: {idx_error}")

        # Define the textbook content directory
        textbook_directory = Path(__file__).parent  # This should be the RAG-backend directory
        chapters_dir = textbook_directory / ".." / "docs" / "chapters"

        if not chapters_dir.exists():
            logger.error(f"Textbook content directory does not exist: {chapters_dir}")
            # Try alternative path - maybe it's in a data directory
            data_dir = textbook_directory / ".." / ".." / "data"
            if data_dir.exists():
                chapters_dir = data_dir / "chapters"
            else:
                # Last attempt - maybe it's in the parent directory
                alt_dir = textbook_directory / ".." / "docs" / "chapters"
                if alt_dir.exists():
                    chapters_dir = alt_dir
                else:
                    logger.error("No textbook content directory found. Looking for 'docs/chapters' or 'data/chapters'")
                    # Even if no content is found, ensure the collection exists
                    logger.info("Proceeding with empty collection - collection exists and is ready for use")
                    return

        logger.info(f"Loading textbook content from: {chapters_dir}")

        # Process each chapter file
        chapter_files = list(chapters_dir.glob("*.md"))
        if not chapter_files:
            logger.warning(f"No markdown files found in {chapters_dir}")
            # Even if no content is found, ensure the collection exists
            logger.info("Proceeding with empty collection - collection exists and is ready for use")
            return

        total_chunks = 0
        for chapter_file in chapter_files:
            logger.info(f"Processing chapter: {chapter_file.name}")

            try:
                # Read chapter content
                with open(chapter_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                # Extract chapter ID from filename
                chapter_id = chapter_file.stem  # Remove .md extension

                # Determine module based on chapter name
                if "introduction" in chapter_id.lower():
                    module_id = "module-0"
                elif "ros2" in chapter_id.lower():
                    module_id = "module-1"
                elif "simulation" in chapter_id.lower() or "digital" in chapter_id.lower() or "physics" in chapter_id.lower():
                    module_id = "module-2"
                elif "isaac" in chapter_id.lower():
                    module_id = "module-3"
                elif "vla" in chapter_id.lower():
                    module_id = "module-4"
                elif "conclusion" in chapter_id.lower():
                    module_id = "module-5"
                else:
                    module_id = "module-unknown"

                # Get the chunker service
                chunker_service = get_chunker_service(qdrant_client, collection_name)

                # Chunk the document
                chunks = chunker_service.chunk_document(content, chapter_id, module_id)

                # Store in Qdrant
                chunker_service.store_chunks(chunks)

                chunk_count = len(chunks)
                total_chunks += chunk_count
                logger.info(f"Successfully processed {chunk_count} chunks for chapter {chapter_id}")

            except Exception as e:
                logger.error(f"Failed to process chapter {chapter_file.name}: {e}")
                continue

        logger.info(f"Inserted {total_chunks} chunks into Qdrant collection '{collection_name}'")
        logger.info("Textbook content initialization completed successfully!")

    except Exception as e:
        logger.error(f"Failed to initialize textbook content: {e}")
        raise

if __name__ == "__main__":
    initialize_textbook_content()