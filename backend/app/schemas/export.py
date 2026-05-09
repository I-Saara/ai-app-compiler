from pydantic import BaseModel, Field
from typing import Dict, Any, List

class ExportConfig(BaseModel):
    output_dir: str = Field(..., description="Absolute or relative path to the base output directory")
    dry_run: bool = Field(False, description="If true, generates virtual files in memory but does not write to disk")
    force_overwrite: bool = Field(False, description="If true, bypasses hash checking and forcefully overwrites files")

class FileNode(BaseModel):
    path: str = Field(..., description="Relative path from the output directory")
    content: str = Field(..., description="The raw string content of the file")
    hash: str = Field(..., description="SHA-256 hash of the content")
    generated_by: str = Field(..., description="The compiler stage or exporter that generated this file")

class ExportManifest(BaseModel):
    files: Dict[str, FileNode] = Field(default_factory=dict, description="Dictionary mapping relative paths to FileNodes")
    version: str = Field("1.0.0", description="Compiler version used for generation")
