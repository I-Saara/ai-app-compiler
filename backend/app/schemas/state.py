from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from .db import DBSchema
from .api import APISchema
from .ui import UISchema
from .auth import AuthSchema
from .graph import DependencyGraph
from .ir import IRSchema
from .architecture import SystemArchitecture
from .repair import RepairTrace
from .export import ExportManifest

class CompilerState(BaseModel):
    """
    Immutable state of the compiler pipeline, tracking execution of each stage.
    """
    prompt: str = Field(..., description="The raw natural language prompt")
    
    extracted_intent: Optional[Dict[str, Any]] = None
    ir: Optional[IRSchema] = None
    system_design: Optional[SystemArchitecture] = None
    
    db_schema: Optional[DBSchema] = None
    api_schema: Optional[APISchema] = None
    ui_schema: Optional[UISchema] = None
    auth_schema: Optional[AuthSchema] = None
    
    dependency_graph: Optional[Dict[str, Any]] = Field(None, description="Serialized NetworkX Node-Link data")
    
    validation_errors: list[Dict[str, Any]] = Field(default_factory=list)
    is_valid: bool = True
    
    repair_history: list[RepairTrace] = Field(default_factory=list)
    
    export_manifest: Optional[ExportManifest] = None
    
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadata for tracking token usage, latency, etc.")
