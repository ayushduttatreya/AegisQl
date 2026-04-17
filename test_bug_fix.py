from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def run_tests():
    tests = [
        "hi",
        "hellooo",
        "what tables exist",
        "top customers by revenue",
    ]
    for q in tests:
        print(f"--- Testing: '{q}' ---")
        try:
            res = client.post("/api/query", json={"query": q, "session_id": "test"})
            print(f"Status: {res.status_code}")
            data = res.json()
            print(f"Type: {data.get('type')}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    run_tests()
