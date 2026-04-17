from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def run_tests():
    q = "top customers"
    print(f"\n--- Testing Analyst Engine: '{q}' ---")
    try:
        res = client.post("/api/query", json={"query": q, "session_id": "test_analysis"})
        print(f"Status: {res.status_code}")
        data = res.json()
        print(f"Insight: {data.get('data', {}).get('insight')}")
        
        analysis = data.get("data", {}).get("analysis")
        print("Analysis Keys:", list(analysis.keys()) if analysis else "No analysis")
        
        trace = data.get("trace", [])
        trace_steps = [t["step"] for t in trace]
        print(f"Trace Steps:", trace_steps)
        if "ANALYSIS_GENERATION" in trace_steps:
             print("Analysis Generation Traced!")
        if "ANALYSIS_EXECUTION" in trace_steps:
             print("Analysis Execution Traced!")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    run_tests()
