from google import genai
import inspect
from backend.config import settings

def test_gemini():
    api_key = settings.gemini_api_key
    print(f"[DEBUG] Raw API Key from settings (first 6 chars): {api_key[:6] if api_key else 'NONE'}")
    print(f"[DEBUG] Key length: {len(api_key) if api_key else 0}")
    
    if not api_key:
        print("FAIL: API Key is None/empty")
        return
        
    try:
        # Step 2 isolated test
        client = genai.Client(api_key=api_key)
        
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents="Say hello"
        )
        print("SUCCESS! API Key is fully valid.")
        print(f"Response: {response.text}")
    except Exception as e:
        print(f"FAIL: The isolated test threw an error.")
        print(f"Error Type: {type(e).__name__}")
        print(f"Error Message: {e}")

if __name__ == "__main__":
    test_gemini()
