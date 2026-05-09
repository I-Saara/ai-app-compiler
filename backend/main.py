import types, sys
# Stub out google.genai if the real SDK is not installed (or for offline mode)
if 'google' not in sys.modules:
    google_stub = types.ModuleType('google')
    genai_stub = types.ModuleType('google.genai')
    class DummyClient:
        def __init__(self, *args, **kwargs):
            pass
        class _Models:
            def generate_content(self, *args, **kwargs):
                raise Exception('429 RESOURCE_EXHAUSTED: Quota exceeded')
        @property
        def models(self):
            return self._Models()
    genai_stub.Client = DummyClient
    genai_stub.types = types
    google_stub.genai = genai_stub
    sys.modules['google'] = google_stub
    sys.modules['google.genai'] = genai_stub

import os
sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI
from app.config import settings
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router

app = FastAPI(
    title="AI App Compiler",
    description="Deterministic compiler API for converting natural language to verified AST codebases.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.ALLOWED_ORIGINS.split(',')],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")

@app.get("/health", tags=["monitoring"])
async def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
