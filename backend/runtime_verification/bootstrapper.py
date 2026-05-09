import os
import time
import subprocess
import requests
import socket
import logging

logger = logging.getLogger(__name__)

def get_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        return s.getsockname()[1]

class AppBootstrapper:
    def __init__(self, app_dir: str):
        self.app_dir = app_dir
        self.port = get_free_port()
        self.process = None

    def start(self) -> bool:
        backend_dir = os.path.join(self.app_dir, "backend")
        if not os.path.exists(os.path.join(backend_dir, "main.py")):
            logger.error(f"Cannot boot: main.py not found in {backend_dir}")
            return False

        logger.info(f"Booting FastAPI app from {backend_dir} on port {self.port}...")
        
        env = os.environ.copy()
        env["PYTHONPATH"] = backend_dir

        self.process = subprocess.Popen(
            ["uvicorn", "main:app", "--port", str(self.port)],
            cwd=backend_dir,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        # Wait for the app to start by polling /health
        return self._wait_for_health()

    def _wait_for_health(self, timeout: int = 10) -> bool:
        start_time = time.time()
        url = f"http://127.0.0.1:{self.port}/health"
        
        while time.time() - start_time < timeout:
            if self.process.poll() is not None:
                # Process died
                stderr = self.process.stderr.read()
                logger.error(f"App crashed during startup: {stderr}")
                return False
                
            try:
                res = requests.get(url)
                if res.status_code == 200:
                    logger.info("App is healthy and serving requests.")
                    return True
            except requests.exceptions.ConnectionError:
                pass
            
            time.sleep(0.5)
            
        logger.error(f"App failed to become healthy within {timeout}s.")
        return False

    def stop(self):
        if self.process and self.process.poll() is None:
            logger.info("Stopping app...")
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            logger.info("App stopped.")
