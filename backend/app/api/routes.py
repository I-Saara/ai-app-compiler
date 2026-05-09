import os
import time
from fastapi import APIRouter, HTTPException
from typing import Dict, Any

from .schemas import CompileRequest, CompileResponse, CompileMetrics
from ..compiler.engine.pipeline import PipelineOrchestrator
from ..compiler.engine.export_engine import ExportEngine
from ..schemas.export import ExportConfig
from ..compiler.stages.intent_extraction import IntentExtractionStage
from ..compiler.stages.system_design import SystemDesignStage
from ..compiler.stages.db_generator import DBGeneratorStage
from ..compiler.stages.api_generator import APIGeneratorStage
from ..compiler.stages.ui_generator import UIGeneratorStage

router = APIRouter()

def get_orchestrator() -> PipelineOrchestrator:
    stages = [
        IntentExtractionStage(),
        SystemDesignStage(),
        DBGeneratorStage(),
        APIGeneratorStage(),
        UIGeneratorStage()
    ]
    return PipelineOrchestrator(stages=stages, max_repairs_per_stage=3)

@router.get("/health")
def health_check():
    return {"status": "ok", "service": "ai-app-compiler"}

@router.get("/metrics")
def get_metrics():
    return {"compile_requests": "not_implemented"}

@router.post("/compile", response_model=CompileResponse)
def compile_app(req: CompileRequest):
    if not req.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")
        
    if not os.environ.get("GEMINI_API_KEY"):
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY environment variable is missing")

    start_time = time.perf_counter()
    
    orchestrator = get_orchestrator()
    state = orchestrator.compile(req.prompt)
    
    # Run the exporter if the AST generated successfully
    if state.is_valid:
        export_start = time.perf_counter()
        config = ExportConfig(output_dir=req.output_dir, dry_run=req.dry_run, force_overwrite=req.force_overwrite)
        exporter = ExportEngine(config=config)
        state = exporter.export(state)
        export_end = time.perf_counter()
        state.metadata["execution_times_ms"]["ExportEngine"] = round((export_end - export_start) * 1000, 2)
        
    total_time = round((time.perf_counter() - start_time) * 1000, 2)
    
    metrics = CompileMetrics(
        execution_times_ms=state.metadata.get("execution_times_ms", {}),
        total_latency_ms=total_time,
        repair_attempts=len(state.repair_history)
    )
    
    return CompileResponse(
        success=state.is_valid,
        message="Compilation completed successfully" if state.is_valid else "Compilation failed",
        export_directory=req.output_dir if state.is_valid and not req.dry_run else None,
        
        ir_ast=state.ir.model_dump() if state.ir else None,
        architecture_ast=state.system_design.model_dump() if state.system_design else None,
        db_ast=state.db_schema.model_dump() if state.db_schema else None,
        api_ast=state.api_schema.model_dump() if state.api_schema else None,
        ui_ast=state.ui_schema.model_dump() if state.ui_schema else None,
        
        entities_count=len(state.system_design.entities) if state.system_design else 0,
        tables_count=len(state.db_schema.tables) if state.db_schema else 0,
        endpoints_count=len(state.api_schema.endpoints) if state.api_schema else 0,
        components_count=len(state.ui_schema.components) if state.ui_schema else 0,
        metrics=metrics,
        repair_history=state.repair_history,
        validation_errors=state.validation_errors
    )
