"""
Startup ingestion pipeline for the Physical AI & Humanoid Robotics textbook
This script loads textbook content from local files and populates the Qdrant collection
"""
import os
import logging
from pathlib import Path
from config.qdrant_config import qdrant_config
from services.chunking_service import get_chunker_service

logger = logging.getLogger(__name__)

def initialize_textbook_content():
    """
    Initialize the Qdrant collection with textbook content from local files
    """
    logger.info("=== Starting textbook content initialization ===")
    logger.info(f"Current working directory: {Path.cwd()}")
    logger.info(f"Script location: {Path(__file__)}")
    logger.info(f"Environment variables: QDRANT_URL exists={bool(os.getenv('QDRANT_URL'))}, QDRANT_API_KEY exists={bool(os.getenv('QDRANT_API_KEY'))}")

    try:
        # Get Qdrant client and collection name
        qdrant_client = qdrant_config.get_client()
        collection_name = qdrant_config.get_collection_name()

        logger.info(f"Using Qdrant collection: {collection_name}")

        # Create collection if it doesn't exist
        qdrant_config.create_collection()

        # Define the textbook content directory with multiple fallback paths for Hugging Face Spaces
        script_dir = Path(__file__).parent
        possible_paths = [
            script_dir / ".." / "docs" / "chapters",  # RAG-backend/../docs/chapters
            Path("docs") / "chapters",  # Relative to current working directory
            Path.cwd() / "docs" / "chapters",  # Current working directory
            Path("..") / "docs" / "chapters",  # One level up from current directory
            script_dir.parent / "docs" / "chapters",  # Parent of RAG-backend directory
        ]

        chapters_dir = None
        for path in possible_paths:
            resolved_path = path.resolve()
            if resolved_path.exists():
                chapters_dir = resolved_path
                logger.info(f"✅ Found chapters directory at: {resolved_path}")
                break
            else:
                logger.debug(f"❌ Path does not exist: {resolved_path}")

        if chapters_dir is None:
            logger.error("❌ No textbook content directory found in any expected location")
            logger.error("Expected locations: " + ", ".join(str(p.resolve()) for p in possible_paths))

            # Check what directories DO exist for debugging
            current_dir = Path.cwd()
            logger.info(f"🔍 Current directory contents: {list(current_dir.iterdir())}")
            parent_dir = current_dir.parent
            logger.info(f"🔍 Parent directory contents: {list(parent_dir.iterdir())}")

            # Even if no content is found, ensure the collection exists
            logger.warning("⚠️ Proceeding with empty collection - no content found to ingest")
            return

        # List all markdown files in the directory
        logger.info(f"🔍 Looking for markdown files in: {chapters_dir}")
        chapter_files = list(chapters_dir.glob("*.md"))

        if not chapter_files:
            logger.warning(f"⚠️ No markdown files found in {chapters_dir}")
            logger.info(f"📁 Directory contents: {list(chapters_dir.iterdir())}")

            # Check for other file types that might indicate the directory exists but has wrong extension
            all_files = list(chapters_dir.iterdir())
            if all_files:
                logger.info(f"📁 All files in directory: {[f.name for f in all_files]}")
            else:
                logger.warning("📁 Directory is empty")

            # Even if no content is found, ensure the collection exists
            logger.warning("⚠️ Proceeding with empty collection - no markdown files found")
            return

        logger.info(f"✅ Found {len(chapter_files)} markdown files to process")

        # Log which files will be processed
        for chapter_file in chapter_files:
            logger.info(f"📖 Will process: {chapter_file.name} (size: {chapter_file.stat().st_size} bytes)")

        total_chunks = 0

        # Process each chapter file
        for chapter_file in chapter_files:
            logger.info(f"🔄 Processing chapter: {chapter_file.name}")

            try:
                # Read chapter content
                logger.debug(f"Reading content from: {chapter_file}")
                with open(chapter_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                logger.debug(f"Content length: {len(content)} characters")

                # Extract chapter ID from filename
                chapter_id = chapter_file.stem  # Remove .md extension
                logger.debug(f"Chapter ID: {chapter_id}")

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

                logger.debug(f"Module ID: {module_id}")

                # Get the chunker service
                logger.debug("Getting chunker service...")
                chunker_service = get_chunker_service(qdrant_client, collection_name)

                # Chunk the document
                logger.debug("Chunking document...")
                chunks = chunker_service.chunk_document(content, chapter_id, module_id)

                logger.info(f"Chunked into {len(chunks)} chunks")

                # Store in Qdrant
                logger.debug("Storing chunks in Qdrant...")
                chunker_service.store_chunks(chunks)

                chunk_count = len(chunks)
                total_chunks += chunk_count
                logger.info(f"✅ Successfully processed {chunk_count} chunks for chapter {chapter_id}")

            except Exception as e:
                logger.error(f"❌ Failed to process chapter {chapter_file.name}: {e}")
                import traceback
                logger.error(f"Full traceback: {traceback.format_exc()}")
                continue

        # Verify the ingestion by checking collection info
        collection_info = qdrant_config.get_collection_info()
        if collection_info:
            logger.info(f"📊 Final collection status: {collection_info['vectors_count']} vectors in collection")
            logger.info(f"📊 Total chunks ingested: {total_chunks}")
        else:
            logger.warning("⚠️ Could not verify collection status after ingestion")

        logger.info("🎉 Textbook content initialization completed successfully!")
        logger.info("=== Ingestion pipeline finished ===")

    except Exception as e:
        logger.error(f"❌ Failed to initialize textbook content: {e}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
        raise

if __name__ == "__main__":
    initialize_textbook_content()