from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from ..schemas.repair import RepairTrace

class CompileRequest(BaseModel):
    prompt: str = Field(..., description="The natural language description of the application to build")
    output_dir: str = Field("output/generated_app", description="Path where the exporter should write the physical files")
    dry_run: bool = Field(False, description="If true, generates files in memory but does not write to disk")
    force_overwrite: bool = Field(False, description="If true, overwrites any manually modified files in the output directory")

class CompileMetrics(BaseModel):
    execution_times_ms: Dict[str, float] = Field(default_factory=dict, description="Latency of each stage in milliseconds")
    total_latency_ms: float = Field(0.0)
    repair_attempts: int = Field(0)

class CompileResponse(BaseModel):
    success: bool
    message: str
    export_directory: Optional[str] = None
    
    # Raw ASTs
    ir_ast: Optional[Dict[str, Any]] = None
    architecture_ast: Optional[Dict[str, Any]] = None
    db_ast: Optional[Dict[str, Any]] = None
    api_ast: Optional[Dict[str, Any]] = None
    ui_ast: Optional[Dict[str, Any]] = None
    
    # Summaries
    entities_count: int = 0
    tables_count: int = 0
    endpoints_count: int = 0
    components_count: int = 0
    
    # Telemetry
    metrics: CompileMetrics
    repair_history: List[RepairTrace] = Field(default_factory=list)
    validation_errors: List[Dict[str, Any]] = Field(default_factory=list)
