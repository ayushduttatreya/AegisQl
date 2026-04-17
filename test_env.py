import sys
import os

sys.path.append(os.path.dirname(__file__))

try:
    from backend.config import settings
    key = settings.gemini_api_key
    print(f"Key loaded: {'YES' if key else 'NO'}")
    print(f"Length: {len(key)}")
    print(f"Starts with AIzaSy: {key.startswith('AIzaSy')}")
    has_quotes = '"' in key or "'" in key
    has_spaces = " " in key
    print(f"Has quotes: {has_quotes}")
    print(f"Has spaces: {has_spaces}")
except Exception as e:
    print(f"Error loading config: {e}")
