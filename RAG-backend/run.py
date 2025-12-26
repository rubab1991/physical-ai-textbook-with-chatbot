import subprocess
import sys
import os

def install_requirements():
    """Install required packages"""
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])

def main():
    """Main entry point for Hugging Face Spaces"""
    print("Installing requirements...")
    install_requirements()

    print("Starting RAG backend...")

    # Set environment variables for Hugging Face Spaces
    os.environ.setdefault("PORT", "7860")

    import uvicorn
    from main import app

    # Run the FastAPI app
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 7860)),
        log_level="info"
    )

if __name__ == "__main__":
    main()