"""
Qdrant Embeddings Verification and Insertion Script

This script checks that embeddings are correctly generated and inserted into the
'textbook_chunks' collection in Qdrant Cloud with proper vector size (384) and payloads.
"""

import os
import logging
from typing import List, Dict, Any
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import Distance, VectorParams
from pathlib import Path

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class QdrantEmbeddingManager:
    def __init__(self):
        # Initialize Qdrant client with cloud configuration
        self.qdrant_url = os.getenv("QDRANT_URL")
        self.qdrant_api_key = os.getenv("QDRANT_API_KEY")
        self.collection_name = os.getenv("QDRANT_COLLECTION_NAME", "textbook_chunks")

        if not self.qdrant_url or not self.qdrant_api_key:
            raise ValueError("QDRANT_URL or QDRANT_API_KEY is missing from environment variables")

        self.client = QdrantClient(
            url=self.qdrant_url,
            api_key=self.qdrant_api_key
        )

        # Initialize embedding model (all-MiniLM-L6-v2 with 384-dim vectors)
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        logger.info(f"✅ Loaded embedding model: all-MiniLM-L6-v2 (vector size: {self.model.get_sentence_embedding_dimension()})")

        # Verify vector size is 384
        self.vector_size = self.model.get_sentence_embedding_dimension()
        if self.vector_size != 384:
            logger.warning(f"⚠️  Model vector size is {self.vector_size}, expected 384")
        else:
            logger.info(f"✅ Model vector size confirmed as {self.vector_size}")

    def create_collection_if_not_exists(self):
        """Create the textbook_chunks collection with proper configuration"""
        try:
            # Check if collection exists - use a more robust approach due to API compatibility issues
            collection_exists = False
            try:
                # Try to get collection info (this may fail due to compatibility issues)
                collections = self.client.get_collections().collections
                collection_names = [c.name for c in collections]
                collection_exists = self.collection_name in collection_names
            except Exception as e:
                logger.warning(f"Warning getting collection list: {e}")
                # Try to get specific collection to check if it exists
                try:
                    # Try to get the collection directly
                    self.client.get_collection(self.collection_name)
                    collection_exists = True
                    logger.info(f"ℹ️ Collection '{self.collection_name}' already exists")
                except Exception:
                    collection_exists = False

            if not collection_exists:
                logger.info(f"Creating collection: {self.collection_name}")

                # Create collection with 384-dimensional vectors (for all-MiniLM-L6-v2)
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=384,  # Expected size for all-MiniLM-L6-v2
                        distance=Distance.COSINE
                    )
                )

                # Create payload indexes for better filtering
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

                logger.info(f"✅ Collection '{self.collection_name}' created successfully")
            else:
                logger.info(f"ℹ️ Collection '{self.collection_name}' already exists")

                # Try to get existing collection info (with error handling for compatibility)
                try:
                    collection_info = self.client.get_collection(self.collection_name)
                    logger.info(f"Collection vectors size: {collection_info.config.params.vectors.size}")
                    logger.info(f"Current points count: {collection_info.points_count}")
                except Exception as e:
                    logger.warning(f"Could not get detailed collection info due to API compatibility: {e}")
                    # Still continue as collection exists

        except Exception as e:
            logger.error(f"❌ Error creating collection: {e}")
            raise

    def load_textbook_content(self) -> List[Dict[str, Any]]:
        """
        Load textbook content from local files.
        This function looks for markdown files in docs/chapters directory.
        """
        import uuid  # Import here to avoid global import
        textbook_directory = Path(__file__).parent
        chapters_dir = textbook_directory / "docs" / "chapters"

        if not chapters_dir.exists():
            logger.warning(f"Chapters directory does not exist: {chapters_dir}")
            # Try alternative paths
            alt_paths = [
                Path(__file__).parent / ".." / "docs" / "chapters",
                Path(__file__).parent / ".." / ".." / "docs" / "chapters",
                Path(__file__).parent / "data" / "chapters"
            ]

            for alt_path in alt_paths:
                if alt_path.exists():
                    chapters_dir = alt_path
                    logger.info(f"Found chapters directory at: {chapters_dir}")
                    break
            else:
                logger.warning("No chapters directory found, creating sample content...")
                # Create sample textbook content for testing
                return self.create_sample_content()

        # Process chapter files
        chapter_files = list(chapters_dir.glob("*.md"))
        if not chapter_files:
            logger.warning(f"No markdown files found in {chapters_dir}")
            return self.create_sample_content()

        textbook_content = []
        for chapter_file in chapter_files:
            try:
                with open(chapter_file, 'r', encoding='utf-8') as f:
                    content = f.read()

                # Extract chapter ID from filename
                chapter_id = chapter_file.stem

                # Determine module based on chapter name
                module_id = self.determine_module_id(chapter_id)

                # Create content chunks (simple approach - you might want more sophisticated chunking)
                chunks = self.simple_chunk_text(content, max_length=512)

                for i, chunk in enumerate(chunks):
                    import uuid
                    # Generate a proper UUID for the point ID as required by Qdrant Cloud
                    point_id = str(uuid.uuid4())
                    textbook_content.append({
                        "id": point_id,
                        "original_id": f"{chapter_id}_chunk_{i}",  # Keep original ID for reference
                        "content": chunk,
                        "chapter_id": chapter_id,
                        "module_id": module_id,
                        "source_file": str(chapter_file)
                    })

                logger.info(f"Processed {len(chunks)} chunks from {chapter_file.name}")

            except Exception as e:
                logger.error(f"Error processing {chapter_file.name}: {e}")
                continue

        return textbook_content

    def create_sample_content(self) -> List[Dict[str, Any]]:
        """Create sample textbook content for testing if no real content is available"""
        logger.info("Creating sample textbook content for testing...")

        sample_chapters = [
            {
                "chapter_id": "introduction",
                "module_id": "module-0",
                "content": """# Introduction to Physical AI & Humanoid Robotics

Physical AI represents the intersection of artificial intelligence and physical systems.
This chapter introduces the fundamental concepts of how AI can be applied to physical robots,
particularly humanoid robots that interact with the real world.

## Key Concepts
- Embodied AI: AI systems that interact with the physical world
- Sensorimotor learning: Learning through interaction with the environment
- Physical reasoning: Understanding how objects behave in physical space
- Humanoid robotics: Robots designed with human-like form and capabilities

## Learning Objectives
- Understand the difference between traditional AI and Physical AI
- Recognize the challenges in embodied AI systems
- Appreciate the role of humanoid robots in AI research
"""
            },
            {
                "chapter_id": "ros2_foundations",
                "module_id": "module-1",
                "content": """# ROS 2 Foundations - The Robotic Nervous System

ROS 2 (Robot Operating System 2) provides the communication framework for robotic applications.
It enables different software components to communicate with each other, forming the nervous system of a robot.

## Core Components
- Nodes: Individual processes that perform computation
- Topics: Streams of data that nodes publish and subscribe to
- Services: Synchronous request/response communication
- Actions: Goal-oriented communication with feedback
- Parameters: Configuration values that can be changed at runtime

## Communication Patterns
ROS 2 uses DDS (Data Distribution Service) as its underlying communication layer,
providing reliable, real-time communication between nodes.
"""
            },
            {
                "chapter_id": "simulation_basics",
                "module_id": "module-2",
                "content": """# Simulation Basics - Creating Digital Twins

Simulation is crucial for developing and testing robotic systems before deployment.
Digital twins allow us to test algorithms in a safe, controlled environment.

## Physics Simulation
- Collision detection and response
- Rigid body dynamics
- Contact simulation
- Material properties

## Sensor Simulation
- Camera sensors
- LIDAR sensors
- IMU (Inertial Measurement Unit)
- Force/torque sensors

## Benefits of Simulation
- Safe testing environment
- Faster iteration cycles
- Cost-effective development
- Reproducible experiments
"""
            }
        ]

        import uuid  # Import here as well
        textbook_content = []
        for chapter in sample_chapters:
            # Create content chunks
            chunks = self.simple_chunk_text(chapter["content"], max_length=512)

            for i, chunk in enumerate(chunks):
                point_id = str(uuid.uuid4())
                textbook_content.append({
                    "id": point_id,
                    "original_id": f"{chapter['chapter_id']}_chunk_{i}",  # Keep original ID for reference
                    "content": chunk,
                    "chapter_id": chapter["chapter_id"],
                    "module_id": chapter["module_id"],
                    "source_file": "sample_content"
                })

        logger.info(f"Created {len(textbook_content)} sample content chunks")
        return textbook_content

    def simple_chunk_text(self, text: str, max_length: int = 512) -> List[str]:
        """Simple text chunking - split by paragraphs while respecting max length"""
        paragraphs = text.split('\n\n')
        chunks = []
        current_chunk = ""

        for paragraph in paragraphs:
            # If adding this paragraph would exceed max length, save current chunk and start new one
            if len(current_chunk) + len(paragraph) > max_length and current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = paragraph
            else:
                # Add paragraph to current chunk
                if current_chunk:
                    current_chunk += "\n\n" + paragraph
                else:
                    current_chunk = paragraph

        # Add the last chunk if it exists
        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        # If any chunk is still too long, split by sentences
        final_chunks = []
        for chunk in chunks:
            if len(chunk) <= max_length:
                final_chunks.append(chunk)
            else:
                # Split long chunk by sentences
                sentences = chunk.split('. ')
                temp_chunk = ""
                for sentence in sentences:
                    sentence = sentence.strip() + ". "
                    if len(temp_chunk) + len(sentence) <= max_length:
                        temp_chunk += sentence
                    else:
                        if temp_chunk.strip():
                            final_chunks.append(temp_chunk.strip())
                        temp_chunk = sentence
                if temp_chunk.strip():
                    final_chunks.append(temp_chunk.strip())

        return final_chunks

    def determine_module_id(self, chapter_id: str) -> str:
        """Determine module ID based on chapter name"""
        chapter_lower = chapter_id.lower()

        if "introduction" in chapter_lower:
            return "module-0"
        elif "ros2" in chapter_lower or "ros" in chapter_lower:
            return "module-1"
        elif "simulation" in chapter_lower or "digital" in chapter_lower or "physics" in chapter_lower:
            return "module-2"
        elif "isaac" in chapter_lower:
            return "module-3"
        elif "vla" in chapter_lower:
            return "module-4"
        elif "conclusion" in chapter_lower:
            return "module-5"
        else:
            return "module-unknown"

    def generate_embeddings(self, content_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate embeddings for all content chunks"""
        logger.info(f"Generating embeddings for {len(content_list)} content chunks...")

        embedded_content = []

        for i, item in enumerate(content_list):
            try:
                # Generate embedding for the content
                embedding = self.model.encode(item["content"])

                # Verify embedding shape
                if len(embedding) != self.vector_size:
                    logger.warning(f"Embedding size mismatch for item {i}: expected {self.vector_size}, got {len(embedding)}")

                # Add embedding to the item
                embedded_item = {
                    **item,
                    "embedding": embedding.tolist()  # Convert to list for JSON serialization
                }

                embedded_content.append(embedded_item)

                # Log progress every 10 items
                if (i + 1) % 10 == 0:
                    logger.info(f"Processed {i + 1}/{len(content_list)} embeddings...")

            except Exception as e:
                logger.error(f"Error generating embedding for item {i}: {e}")
                continue

        logger.info(f"✅ Generated embeddings for {len(embedded_content)} content chunks")
        return embedded_content

    def upsert_embeddings_to_qdrant(self, embedded_content: List[Dict[str, Any]]):
        """Upsert embeddings to the Qdrant collection"""
        if not embedded_content:
            logger.warning("No embedded content to upsert")
            return

        logger.info(f"Upserting {len(embedded_content)} embeddings to Qdrant collection: {self.collection_name}")

        # Prepare points for upsert
        points = []
        for item in embedded_content:
            point = models.PointStruct(
                id=item["id"],
                vector=item["embedding"],
                payload={
                    "content": item["content"],
                    "chapter_id": item["chapter_id"],
                    "module_id": item["module_id"],
                    "source_file": item.get("source_file", ""),
                    "chunk_id": item["id"]
                }
            )
            points.append(point)

        # Upsert points to Qdrant
        try:
            self.client.upsert(
                collection_name=self.collection_name,
                points=points,
                wait=True  # Wait for operation to complete
            )
            logger.info(f"✅ Successfully upserted {len(points)} embeddings to Qdrant")
        except Exception as e:
            logger.error(f"❌ Error upserting embeddings to Qdrant: {e}")
            raise

    def verify_collection_content(self):
        """Verify the collection has the expected points and count them"""
        try:
            # Get collection info (with error handling for compatibility issues)
            points_count = 0
            try:
                collection_info = self.client.get_collection(self.collection_name)
                points_count = collection_info.points_count
                logger.info(f"Collection '{self.collection_name}' has {points_count} points")
                logger.info(f"Vector size: {collection_info.config.params.vectors.size}")
                logger.info(f"Distance: {collection_info.config.params.vectors.distance}")
            except Exception as e:
                logger.warning(f"Could not get detailed collection info due to API compatibility: {e}")
                # Try to count points using scroll as an alternative
                try:
                    # Count points by scrolling through them (in batches)
                    offset = 0
                    batch_size = 100
                    points_count = 0

                    while True:
                        response = self.client.scroll(
                            collection_name=self.collection_name,
                            offset=offset,
                            limit=batch_size,
                            with_payload=False,
                            with_vectors=False
                        )
                        batch_points, next_page = response
                        points_count += len(batch_points)

                        if not next_page:
                            break

                        offset = next_page
                        if len(batch_points) < batch_size:  # Last batch
                            break

                    logger.info(f"Alternative count: Collection '{self.collection_name}' has {points_count} points")
                except Exception as scroll_error:
                    logger.error(f"Could not count points using scroll: {scroll_error}")
                    return 0

            # Sample a few points to verify they have proper embeddings
            if points_count > 0:
                try:
                    sample_size = min(5, points_count)
                    sample_points = self.client.scroll(
                        collection_name=self.collection_name,
                        limit=sample_size,
                        with_payload=True,
                        with_vectors=False  # Don't fetch vectors to avoid compatibility issues
                    )

                    logger.info(f"Sampled {len(sample_points[0])} points for verification:")
                    for i, point in enumerate(sample_points[0]):
                        logger.info(f"  Point {i+1}: ID={point.id}")
                        logger.info(f"    Payload keys: {list(point.payload.keys()) if point.payload else 'None'}")
                        logger.info(f"    Content preview: {str(point.payload.get('content', ''))[:100]}...")
                except Exception as sample_error:
                    logger.warning(f"Could not sample points: {sample_error}")

            return points_count

        except Exception as e:
            logger.error(f"❌ Error verifying collection content: {e}")
            return 0

    def run_complete_process(self):
        """Run the complete process: create collection, load content, generate embeddings, upsert to Qdrant"""
        logger.info("🚀 Starting complete Qdrant embedding process...")

        # Step 1: Create collection if it doesn't exist
        self.create_collection_if_not_exists()

        # Step 2: Load textbook content
        textbook_content = self.load_textbook_content()
        logger.info(f"Loaded {len(textbook_content)} content chunks")

        # Step 3: Generate embeddings
        embedded_content = self.generate_embeddings(textbook_content)

        # Step 4: Upsert embeddings to Qdrant
        self.upsert_embeddings_to_qdrant(embedded_content)

        # Step 5: Verify the collection has the expected content
        final_count = self.verify_collection_content()

        logger.info(f"✅ Process completed successfully! Collection '{self.collection_name}' now has {final_count} embeddings")

        return final_count

def main():
    """Main function to run the embedding verification and insertion process"""
    try:
        # Initialize the Qdrant embedding manager
        manager = QdrantEmbeddingManager()

        # Run the complete process
        final_count = manager.run_complete_process()

        print(f"\nProcess completed successfully!")
        print(f"📊 Total embeddings in collection '{manager.collection_name}': {final_count}")
        print(f"Your embeddings should now be visible in the Qdrant Cloud console")

    except Exception as e:
        logger.error(f"❌ Process failed with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()