import requests
import logging

logger = logging.getLogger(__name__)

class SmokeTester:
    def __init__(self, port: int):
        self.base_url = f"http://127.0.0.1:{port}"
        
    def fetch_schema(self) -> dict:
        logger.info("Fetching OpenAPI schema...")
        res = requests.get(f"{self.base_url}/openapi.json")
        if res.status_code != 200:
            logger.error("Failed to fetch OpenAPI schema.")
            return {}
        return res.json()

    def run_tests(self) -> dict:
        schema = self.fetch_schema()
        if not schema:
            return {"success": False, "error": "No schema available", "routes_tested": 0}

        paths = schema.get("paths", {})
        results = {
            "success": True,
            "routes_tested": 0,
            "passed": 0,
            "failed": 0,
            "details": []
        }

        for path, methods in paths.items():
            if path == "/health":
                continue
                
            for method, details in methods.items():
                results["routes_tested"] += 1
                url = f"{self.base_url}{path}"
                
                logger.info(f"Testing [{method.upper()}] {path}")
                
                try:
                    # We just do a dummy request. 
                    # For POST/PUT, we send an empty JSON payload.
                    if method.upper() in ["POST", "PUT", "PATCH"]:
                        res = requests.request(method.upper(), url, json={})
                    else:
                        res = requests.request(method.upper(), url)
                        
                    # We consider it a "Pass" if we get 200, 201, 422 (Unprocessable Entity - missing body fields), 
                    # or 500 (since the backend handler currently just says `pass`).
                    # A 404 means the route isn't registered, which is a structural failure.
                    if res.status_code != 404:
                        results["passed"] += 1
                        results["details"].append({
                            "route": f"[{method.upper()}] {path}",
                            "status": "PASS",
                            "http_code": res.status_code
                        })
                    else:
                        results["failed"] += 1
                        results["success"] = False
                        results["details"].append({
                            "route": f"[{method.upper()}] {path}",
                            "status": "FAIL",
                            "http_code": res.status_code,
                            "error": "Route returned 404 Not Found"
                        })
                except Exception as e:
                    results["failed"] += 1
                    results["success"] = False
                    results["details"].append({
                        "route": f"[{method.upper()}] {path}",
                        "status": "FAIL",
                        "error": str(e)
                    })

        return results
