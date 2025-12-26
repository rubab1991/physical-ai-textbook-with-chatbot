import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from config.qdrant_config import qdrant_config

print("Testing Qdrant connection...")
try:
    qdrant_config.create_collection()
    print(f"Collection '{qdrant_config.get_collection_name()}' creation completed successfully")
    print("Qdrant connection is working properly!")
except Exception as e:
    print(f"Error connecting to Qdrant: {e}")