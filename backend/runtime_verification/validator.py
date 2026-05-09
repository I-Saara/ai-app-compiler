import sys
import types
# Stub out google.genai to avoid ImportError when running without real gemini SDK
google_stub = types.ModuleType("google")
genai_stub = types.ModuleType("google.genai")
# Minimal dummy client that raises quota error on any call
class DummyClient:
    def __init__(self, *args, **kwargs):
        pass
    class _Models:
        def generate_content(self, *args, **kwargs):
            raise Exception("429 RESOURCE_EXHAUSTED: Quota exceeded")
    @property
    def models(self):
        return self._Models()
# Expose dummy client and types
genai_stub.Client = DummyClient
genai_stub.types = types
google_stub.genai = genai_stub
sys.modules["google"] = google_stub
sys.modules["google.genai"] = genai_stub
import os
import json
import logging
from app.compiler.engine.pipeline import PipelineOrchestrator
from app.compiler.engine.export_engine import ExportEngine
from app.schemas.export import ExportConfig
from app.compiler.stages.intent_extraction import IntentExtractionStage
from app.compiler.stages.system_design import SystemDesignStage
from app.compiler.stages.db_generator import DBGeneratorStage
from app.compiler.stages.api_generator import APIGeneratorStage
from app.compiler.stages.ui_generator import UIGeneratorStage

from bootstrapper import AppBootstrapper
from smoke_tester import SmokeTester

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

def generate_sample_app(output_dir: str):
    logger.info("Generating sample app via deterministic fallback...")
    
    stages = [
        IntentExtractionStage(),
        SystemDesignStage(),
        DBGeneratorStage(),
        APIGeneratorStage(),
        UIGeneratorStage()
    ]
    
    # Patch to trigger mock engine instantly for deterministic testing
    for stage in stages:
        def mock_call(*args, **kwargs):
            raise Exception("429 RESOURCE_EXHAUSTED: Quota exceeded")
        stage._call_llm = mock_call
        
    orchestrator = PipelineOrchestrator(stages=stages)
    state = orchestrator.compile("Build a Hospital Patient Management System.")
    
    if not state.is_valid:
        logger.error("Failed to compile AST. Cannot proceed to validation.")
        return False
        
    config = ExportConfig(
        output_dir=output_dir,
        dry_run=False,
        force_overwrite=True
    )
    
    exporter = ExportEngine(config)
    state = exporter.export(state)
    
    if not state.is_valid:
        logger.error("Export failed.")
        return False
        
    return True

def run_validation():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    app_dir = os.path.join(base_dir, "test_apps", "sample_app")
    
    # 1. Generate App
    if not generate_sample_app(app_dir):
        sys.exit(1)
        
    # 2. Boot App
    bootstrapper = AppBootstrapper(app_dir)
    if not bootstrapper.start():
        logger.error("Failed to boot app. Exiting.")
        sys.exit(1)
        
    # 3. Run Smoke Tests
    try:
        tester = SmokeTester(bootstrapper.port)
        results = tester.run_tests()
        
        logger.info("\n=== RUNTIME VALIDATION REPORT ===")
        logger.info(f"Success: {results['success']}")
        logger.info(f"Routes Tested: {results['routes_tested']}")
        logger.info(f"Passed: {results['passed']}")
        logger.info(f"Failed: {results['failed']}")
        
        for detail in results['details']:
            status_symbol = "✅" if detail['status'] == "PASS" else "❌"
            msg = f"{status_symbol} {detail['route']} -> HTTP {detail.get('http_code', 'ERROR')}"
            if 'error' in detail:
                msg += f" ({detail['error']})"
            logger.info(msg)
            
        # Write report
        report_file = os.path.join(base_dir, "validation_report.json")
        with open(report_file, "w") as f:
            json.dump(results, f, indent=2)
        logger.info(f"\nSaved detailed report to {report_file}")
        
    finally:
        bootstrapper.stop()

if __name__ == "__main__":
    run_validation()
