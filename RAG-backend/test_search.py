"""
Test script to verify that search functionality works with the stored embeddings
"""
import os
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
import numpy as np

# Load environment variables
load_dotenv()

# Get Qdrant configuration
qdrant_url = os.getenv("QDRANT_URL")
qdrant_api_key = os.getenv("QDRANT_API_KEY")
collection_name = os.getenv("QDRANT_COLLECTION_NAME", "textbook_chunks")

print(f"Testing search functionality...")
print(f"Qdrant URL: {qdrant_url}")
print(f"Collection name: {collection_name}")

# Initialize Qdrant client
client = QdrantClient(
    url=qdrant_url,
    api_key=qdrant_api_key
)

# Initialize embedding model
model = SentenceTransformer('all-MiniLM-L6-v2')
print(f"Using embedding model: all-MiniLM-L6-v2")

# Test search query
test_query = "What is Physical AI and Humanoid Robotics?"

print(f"\nSearching for: '{test_query}'")

try:
    # Generate embedding for the query
    query_embedding = model.encode(test_query).tolist()

    # Perform search in Qdrant
    search_results = client.search(
        collection_name=collection_name,
        query_vector=query_embedding,
        limit=3,
        with_payload=True
    )

    print(f"\nFound {len(search_results)} relevant results:")

    for i, result in enumerate(search_results):
        print(f"\nResult {i+1}:")
        print(f"  Score: {result.score:.4f}")
        print(f"  ID: {result.id}")
        print(f"  Content preview: {result.payload['content'][:200]}...")
        print(f"  Chapter ID: {result.payload.get('chapter_id', 'Unknown')}")
        print(f"  Module ID: {result.payload.get('module_id', 'Unknown')}")

    if len(search_results) > 0:
        print(f"\n✅ SUCCESS: Search functionality is working correctly!")
        print(f"   Found {len(search_results)} relevant chunks for the query")
        print(f"   The chatbot should now be able to retrieve information from the textbook")
    else:
        print(f"\n⚠️  WARNING: No results found for the test query")
        print(f"   This might indicate an issue with the embeddings or search functionality")

except Exception as e:
    print(f"\n❌ ERROR: Search functionality test failed: {e}")
    import traceback
    traceback.print_exc()

print(f"\nTest completed!")