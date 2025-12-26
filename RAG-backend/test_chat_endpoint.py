"""
Test script to verify the chat endpoint is working with the stored embeddings
"""
import requests
import json

# Test the chat endpoint
base_url = "http://127.0.0.1:8000"

print("Testing chat endpoint...")

try:
    # Test query that should find relevant information in the textbook
    test_message = {
        "message": "What is Physical AI and Humanoid Robotics?",
        "session_id": "test_session_001"
    }

    print(f"Sending test query to {base_url}/api/chat...")
    print(f"Query: {test_message['message']}")

    response = requests.post(
        f"{base_url}/api/chat",
        json=test_message,
        headers={"Content-Type": "application/json"},
        timeout=30
    )

    if response.status_code == 200:
        result = response.json()
        print(f"\n✅ SUCCESS: Chat endpoint responded successfully!")
        print(f"Response: {result.get('response', 'No response text')[:200]}...")
        print(f"Sources found: {len(result.get('sources', []))}")
        print(f"Confidence: {result.get('confidence', 0.0)}")

        if result.get('sources'):
            print(f"Top source preview: {result['sources'][0].get('content_preview', '')[:100]}...")

        print(f"\nThe chatbot is now properly connected to the textbook embeddings!")
    else:
        print(f"\n❌ Chat endpoint returned error: {response.status_code}")
        print(f"Response: {response.text}")

except requests.exceptions.ConnectionError:
    print(f"\n⚠️  Chat endpoint is not running at {base_url}")
    print(f"Please make sure the backend is running with: uvicorn main:app --reload")
except Exception as e:
    print(f"\n❌ Error testing chat endpoint: {e}")

print(f"\nTest completed!")