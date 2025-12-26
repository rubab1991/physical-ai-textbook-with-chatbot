"""
Qdrant Collection Creator and Content Ingestor for Physical AI & Humanoid Robotics Textbook

This script connects to a Qdrant instance and creates/updates the textbook_chunks collection
with Physical AI & Humanoid Robotics textbook content.
"""
import os
import logging
import hashlib
from pathlib import Path
from typing import List, Dict, Any
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import Distance, VectorParams
from transformers import AutoTokenizer, AutoModel
import torch
import tiktoken
import time

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def chunk_text(text: str, chunk_size: int = 512) -> List[str]:
    """
    Simple text chunking function
    """
    try:
        tokenizer = tiktoken.get_encoding("cl100k_base")
        tokens = tokenizer.encode(text)

        chunks = []
        for i in range(0, len(tokens), chunk_size):
            chunk_tokens = tokens[i:i + chunk_size]
            chunk_text = tokenizer.decode(chunk_tokens)
            chunks.append(chunk_text)

        return chunks
    except Exception as e:
        logger.error(f"Error chunking text: {e}")
        # Fallback to simple word-based chunking
        words = text.split()
        chunks = []
        for i in range(0, len(words), chunk_size):
            chunk = ' '.join(words[i:i + chunk_size])
            chunks.append(chunk)
        return chunks

def generate_embedding(text: str) -> List[float]:
    """
    Generate embedding for text using sentence-transformers
    """
    try:
        tokenizer = AutoTokenizer.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")
        model = AutoModel.from_pretrained("sentence-transformers/all-MiniLM-L6-v2")

        inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True, max_length=512)

        with torch.no_grad():
            outputs = model(**inputs)
            # Use mean pooling to get sentence embedding
            embedding = outputs.last_hidden_state.mean(dim=1).squeeze().tolist()

        return embedding
    except Exception as e:
        logger.error(f"Error generating embedding: {e}")
        # Fallback: create a simple embedding
        hash_val = int(hashlib.md5(text.encode()).hexdigest(), 16)
        return [(hash_val >> i) % 256 / 128.0 - 1.0 for i in range(384)]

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

def load_textbook_content(content_dir: str = "docs/chapters") -> List[Dict[str, Any]]:
    """
    Load Physical AI & Humanoid Robotics textbook content from local files
    """
    content_path = Path(content_dir)

    if not content_path.exists():
        logger.error(f"Content directory does not exist: {content_dir}")
        # Try alternative path
        alt_path = Path("..") / content_dir
        if alt_path.exists():
            content_path = alt_path
        else:
            logger.error(f"Alternative content directory does not exist: {alt_path}")
            return []

    logger.info(f"Loading textbook content from: {content_path}")

    chapters = []
    chapter_files = list(content_path.glob("*.md"))

    if not chapter_files:
        logger.warning(f"No markdown files found in {content_path}")
        return []

    for chapter_file in chapter_files:
        logger.info(f"Processing chapter: {chapter_file.name}")

        try:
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

            chapters.append({
                "chapter_id": chapter_id,
                "module_id": module_id,
                "content": content
            })

        except Exception as e:
            logger.error(f"Failed to process chapter {chapter_file.name}: {e}")
            continue

    logger.info(f"Loaded {len(chapters)} chapters from {content_path}")
    return chapters

def process_and_embed_content(chapters: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Process chapters, chunk content, and generate embeddings
    """
    logger.info("Processing chapters, chunking content, and generating embeddings...")

    all_chunks = []
    total_chunks = 0

    for i, chapter in enumerate(chapters):
        logger.info(f"Processing chapter {i+1}/{len(chapters)}: {chapter['chapter_id']}")

        # Chunk the content
        content_chunks = chunk_text(chapter['content'])

        for j, chunk in enumerate(content_chunks):
            if not chunk.strip():
                continue

            # Generate embedding for the chunk
            embedding = generate_embedding(chunk)

            # Create a unique ID for this chunk
            chunk_id = f"{chapter['chapter_id']}_chunk_{j}_{int(time.time() * 1000000)}"

            chunk_data = {
                "id": chunk_id,
                "vector": embedding,
                "payload": {
                    "chapter_id": chapter['chapter_id'],
                    "module_id": chapter['module_id'],
                    "content": chunk,
                    "chunk_index": j,
                    "total_chunks": len(content_chunks),
                    "hash": hashlib.md5(chunk.encode()).hexdigest()
                }
            }

            all_chunks.append(chunk_data)
            total_chunks += 1

            # Log progress every 100 chunks
            if total_chunks % 100 == 0:
                logger.info(f"Processed {total_chunks} chunks so far...")

    logger.info(f"Processed and embedded {total_chunks} total chunks")
    return all_chunks

def insert_chunks(client: QdrantClient, collection_name: str, chunks: List[Dict[str, Any]]):
    """
    Insert chunks into the Qdrant collection
    """
    if not chunks:
        logger.warning("No chunks to insert")
        return

    logger.info(f"Inserting {len(chunks)} chunks into collection '{collection_name}'...")

    # Batch insert in chunks of 100 for efficiency
    batch_size = 100
    total_inserted = 0

    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]

        points = []
        for chunk in batch:
            point = models.PointStruct(
                id=chunk["id"],
                vector=chunk["vector"],
                payload=chunk["payload"]
            )
            points.append(point)

        # Insert the batch
        client.upsert(
            collection_name=collection_name,
            points=points
        )

        total_inserted += len(batch)
        logger.info(f"Inserted {total_inserted}/{len(chunks)} chunks...")

    logger.info(f"Successfully inserted {total_inserted} chunks into collection '{collection_name}'")

def get_collection_info(client: QdrantClient, collection_name: str):
    """
    Get information about the collection
    """
    try:
        collection_info = client.get_collection(collection_name=collection_name)
        logger.info(f"Collection '{collection_name}' has {collection_info.points_count} points")
        return collection_info.points_count
    except Exception as e:
        logger.error(f"Error getting collection info: {e}")
        return 0

def main():
    """
    Main function to create collection and ingest content
    """
    logger.info("Starting Qdrant collection creation and content ingestion...")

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
        # If collection exists, check if it has content
        points_count = get_collection_info(client, collection_name)
        if points_count > 0:
            logger.info(f"Collection already has {points_count} points. Skipping content ingestion.")
            return

    # Step 4: Load textbook content
    chapters = load_textbook_content()
    if not chapters:
        logger.error("No textbook content loaded. Exiting.")
        return

    # Step 5: Process and embed content
    chunks = process_and_embed_content(chapters)
    if not chunks:
        logger.error("No chunks generated. Exiting.")
        return

    # Step 6: Insert chunks into collection
    insert_chunks(client, collection_name, chunks)

    # Step 7: Verify the collection has content
    final_points_count = get_collection_info(client, collection_name)
    logger.info(f"Final verification: Collection '{collection_name}' has {final_points_count} points")

    logger.info("Qdrant collection creation and content ingestion completed successfully!")

if __name__ == "__main__":
    main()