"""
Simple script to verify the Qdrant collection
"""
import os
from dotenv import load_dotenv
from qdrant_client import QdrantClient

# Load environment variables
load_dotenv()

def simple_verify():
    print("Simple verification of Qdrant collection...")

    try:
        # Get environment variables
        qdrant_url = os.getenv("QDRANT_URL")
        qdrant_api_key = os.getenv("QDRANT_API_KEY")
        collection_name = os.getenv("QDRANT_COLLECTION_NAME", "textbook_chunks").strip('"\'')

        print(f"Using collection: '{collection_name}'")

        # Initialize client
        client = QdrantClient(
            url=qdrant_url,
            api_key=qdrant_api_key
        )

        # Try to get collection info with basic request
        try:
            # Get list of all collections first
            collections = client.get_collections()
            collection_names = [c.name for c in collections.collections]
            print(f"Available collections: {collection_names}")

            if collection_name in collection_names:
                print(f"✅ Collection '{collection_name}' exists")

                # Get collection info in a simpler way
                collection_info_response = client._client.http.collections_api.get_collection(collection_name)
                collection_info = collection_info_response.dict()

                points_count = collection_info['result']['points_count']
                print(f"📊 Points count: {points_count}")

                if points_count > 0:
                    print("✅ Collection has embeddings - ready for search!")

                    # Try to get a sample point
                    try:
                        records_response = client._client.http.points_api.scroll_points(
                            collection_name=collection_name,
                            scroll_request={'limit': 1, 'with_payload': True, 'with_vector': False}
                        )
                        records = records_response.dict()

                        if records['result']['points']:
                            sample_point = records['result']['points'][0]
                            payload = sample_point.get('payload', {})
                            print(f"Sample point content preview: {str(payload.get('content', 'N/A'))[:100]}...")
                    except Exception as e:
                        print(f"Could not retrieve sample point: {e}")
                else:
                    print("❌ Collection is empty - need to run ingestion")
                    print("Please run: python run_ingestion.py")

            else:
                print(f"❌ Collection '{collection_name}' does not exist")
                print("Please run the ingestion process first")

        except Exception as e:
            print(f"Error accessing collection: {e}")
            import traceback
            traceback.print_exc()
            return False

        print("\nSimple verification completed!")
        return True

    except Exception as e:
        print(f"Simple verification failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    simple_verify()