"""
Diagnostic script to verify RAG backend deployment and configuration
This script can be run to diagnose common issues with the RAG system
"""
import os
import sys
from dotenv import load_dotenv
from config.qdrant_config import qdrant_config
from services.chunking_service import get_chunker_service
from sentence_transformers import SentenceTransformer
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def diagnostic_check():
    """
    Comprehensive diagnostic check for RAG backend deployment
    """
    print("🔍 RAG Backend Diagnostic Check")
    print("=" * 50)

    # Load environment variables
    load_dotenv()
    print("✅ Environment variables loaded")

    # Check required environment variables
    required_vars = [
        'QDRANT_URL',
        'QDRANT_API_KEY',
        'QDRANT_COLLECTION_NAME',
        'OPENROUTER_API_KEY'
    ]

    missing_vars = []
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)

    if missing_vars:
        print(f"❌ Missing required environment variables: {missing_vars}")
        print("   These must be configured in your deployment environment")
        return False
    else:
        print("✅ All required environment variables are present")

    # Check Qdrant connection
    try:
        print(f"\n📍 Qdrant Configuration:")
        print(f"   URL: {os.getenv('QDRANT_URL')}")
        print(f"   Collection: {os.getenv('QDRANT_COLLECTION_NAME', 'textbook_chunks')}")

        client = qdrant_config.get_client()
        collection_name = qdrant_config.get_collection_name()

        print("✅ Successfully connected to Qdrant")

        # Check collection info
        try:
            collection_info = client.get_collection(collection_name)
            print(f"✅ Collection '{collection_name}' exists with {collection_info.points_count} points")
            print(f"   Vector size: {collection_info.config.params.vectors.size}")
            print(f"   Distance: {collection_info.config.params.vectors.distance}")

            if collection_info.points_count == 0:
                print("⚠️  WARNING: Collection is empty - no textbook content has been ingested")
            else:
                print(f"✅ Collection contains {collection_info.points_count} textbook chunks")

        except Exception as e:
            print(f"❌ Could not access collection '{collection_name}': {e}")
            return False

    except Exception as e:
        print(f"❌ Qdrant connection failed: {e}")
        return False

    # Check embedding model
    try:
        print(f"\n🧮 Embedding Model:")
        model = SentenceTransformer('all-MiniLM-L6-v2')
        vector_size = model.get_sentence_embedding_dimension()
        print(f"✅ Embedding model 'all-MiniLM-L6-v2' loaded successfully")
        print(f"   Vector size: {vector_size}")
    except Exception as e:
        print(f"❌ Embedding model failed to load: {e}")
        return False

    # Test chunker service
    try:
        print(f"\n🔍 Testing Chunker Service:")
        chunker = get_chunker_service(client, collection_name)
        print("✅ Chunker service initialized")

        # Test a sample search
        test_query = "Physical AI"
        search_results = chunker.search_chunks(test_query, limit=1)

        if len(search_results) > 0:
            print(f"✅ Search functionality works - found {len(search_results)} result(s)")
            result = search_results[0]
            print(f"   Sample result: Chapter {result.get('chapter_id')}, Score: {result.get('relevance_score'):.3f}")
        else:
            print(f"⚠️  Search returned no results - this could indicate:")
            print(f"   - Empty collection (already checked above)")
            print(f"   - Query embedding mismatch")
            print(f"   - Vector similarity threshold too high")

    except Exception as e:
        print(f"❌ Chunker service test failed: {e}")
        return False

    # Check OpenRouter API
    try:
        print(f"\n🤖 LLM Configuration:")
        openrouter_key = os.getenv('OPENROUTER_API_KEY')
        if openrouter_key and len(openrouter_key) > 10:
            print("✅ OpenRouter API key is configured")
        else:
            print("⚠️  OpenRouter API key may not be properly configured")

    except Exception as e:
        print(f"❌ LLM configuration check failed: {e}")

    print(f"\n✅ Diagnostic check completed successfully!")
    print(f"\n📋 Summary:")
    print(f"   - Environment variables: ✅ Configured")
    print(f"   - Qdrant connection: ✅ Working")
    print(f"   - Collection status: {'✅ Populated' if collection_info.points_count > 0 else '⚠️ Empty'}")
    print(f"   - Search functionality: {'✅ Working' if len(search_results) > 0 else '⚠️ May need verification'}")
    print(f"   - Embedding model: ✅ Loaded")

    print(f"\n💡 If the chatbot still returns fallback messages after this check:")
    print(f"   1. Verify the deployed backend has the same environment variables as local")
    print(f"   2. Check if the deployed backend can access the same Qdrant collection")
    print(f"   3. Confirm the collection name matches between deployment and local setup")

    return True

if __name__ == "__main__":
    success = diagnostic_check()
    if success:
        print(f"\n🎉 RAG backend appears to be properly configured!")
        sys.exit(0)
    else:
        print(f"\n❌ Issues were found with the RAG backend configuration")
        sys.exit(1)