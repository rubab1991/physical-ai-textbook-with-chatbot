"""
Script to manually run the textbook ingestion process
"""
import os
import sys
from dotenv import load_dotenv

# Load environment variables FIRST before any other imports
load_dotenv()

# Now import the functions
from ingestion_pipeline import initialize_textbook_content

def run_ingestion():
    print("Starting textbook ingestion process...")

    try:
        # Run the ingestion process
        initialize_textbook_content()
        print("Textbook ingestion completed successfully!")

    except Exception as e:
        print(f"Textbook ingestion failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    run_ingestion()