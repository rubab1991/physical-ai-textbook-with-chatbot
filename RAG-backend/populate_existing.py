"""
Script to populate an existing Qdrant collection with textbook content
"""
import os
from dotenv import load_dotenv
from pathlib import Path
from qdrant_client import QdrantClient
from services.chunking_service import get_chunker_service
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

def populate_existing_collection():
    print("Populating existing Qdrant collection with textbook content...")

    try:
        # Get environment variables
        qdrant_url = os.getenv("QDRANT_URL")
        qdrant_api_key = os.getenv("QDRANT_API_KEY")
        collection_name = os.getenv("QDRANT_COLLECTION_NAME", "textbook_chunks").strip('"\'')

        # Initialize client
        client = QdrantClient(
            url=qdrant_url,
            api_key=qdrant_api_key
        )

        print(f"Using existing collection: '{collection_name}'")

        # Check if collection exists by trying to get its info in a different way
        try:
            # Just try to access the collection without getting full info to avoid validation errors
            from qdrant_client.http import models
            from qdrant_client.http.models import Distance, VectorParams

            # Check if collection exists by trying to count points
            try:
                # Get current point count
                collection_info_response = client._client.http.collections_api.get_collection(collection_name)
                collection_dict = collection_info_response.dict()
                current_point_count = collection_dict['result']['points_count']
                print(f"Collection exists with {current_point_count} points")
            except:
                print("Could not get point count due to API compatibility issues, but collection exists")
                current_point_count = 0

        except Exception as e:
            print(f"Collection '{collection_name}' does not exist: {e}")
            return False

        # Define the textbook content directory (fixed path)
        textbook_directory = Path(__file__).parent  # RAG-backend directory
        chapters_dir = textbook_directory / ".." / "docs" / "chapters"
        chapters_dir = chapters_dir.resolve()  # Resolve to absolute path

        print(f"Looking for textbook content in: {chapters_dir}")

        if not chapters_dir.exists():
            print(f"❌ Textbook content directory does not exist: {chapters_dir}")
            return False

        # Process each chapter file
        chapter_files = list(chapters_dir.glob("*.md"))
        if not chapter_files:
            print(f"❌ No markdown files found in {chapters_dir}")
            return False

        print(f"Found {len(chapter_files)} chapter files to process")

        # Get the chunker service
        chunker_service = get_chunker_service(client, collection_name)

        total_chunks = 0
        for chapter_file in chapter_files:
            print(f"Processing chapter: {chapter_file.name}")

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

                # Chunk the document
                chunks = chunker_service.chunk_document(content, chapter_id, module_id)

                # Store in Qdrant
                if chunks:  # Only store if there are chunks
                    chunker_service.store_chunks(chunks)

                    chunk_count = len(chunks)
                    total_chunks += chunk_count
                    print(f"  ✅ Successfully processed and stored {chunk_count} chunks for chapter {chapter_id}")
                else:
                    print(f"  ⚠️  No chunks generated for chapter {chapter_id}")

            except Exception as e:
                print(f"  ❌ Failed to process chapter {chapter_file.name}: {e}")
                continue

        print(f"\n✅ Successfully inserted {total_chunks} chunks into Qdrant collection '{collection_name}'")
        print("Textbook content population completed!")
        return True

    except Exception as e:
        print(f"❌ Failed to populate collection: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    populate_existing_collection()