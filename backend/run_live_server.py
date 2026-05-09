import os
import sys
import time
import subprocess
import requests

def run():
    print("="*50)
    print("Running End-to-End Compiler Server Test...")
    print("="*50)
    
    # 1. Ensure API key is set
    if not os.environ.get("GEMINI_API_KEY"):
        print("❌ ERROR: GEMINI_API_KEY environment variable is missing.")
        sys.exit(1)
        
    # 2. Start Uvicorn server in the background
    print("Starting uvicorn server...")
    server_process = subprocess.Popen(["uvicorn", "main:app", "--port", "8000"], cwd=os.path.dirname(__file__))
    
    # Give the server a moment to start
    time.sleep(3)
    
    try:
        # 3. Check health
        resp = requests.get("http://localhost:8000/api/v1/health")
        if resp.status_code == 200:
            print("✅ Server health check passed.")
        else:
            print(f"❌ Server health check failed: {resp.status_code}")
            
        # 4. We will NOT actually run /compile here because it takes 30s and consumes LLM quota
        # But we will prove the endpoint is reachable with an empty payload to see the validation rejection
        resp = requests.post("http://localhost:8000/api/v1/compile", json={"prompt": ""})
        if resp.status_code == 400:
            print("✅ Empty prompt rejection verified.")
        else:
            print(f"❌ Unexpected response: {resp.status_code}")
            
    finally:
        print("Shutting down server...")
        server_process.terminate()
        server_process.wait()
        print("Done.")

if __name__ == "__main__":
    run()
