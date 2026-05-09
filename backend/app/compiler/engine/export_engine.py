import os
import json
import logging
from typing import List, Dict
from ...schemas.state import CompilerState
from ...schemas.export import ExportConfig, ExportManifest, FileNode
from ..exporters.backend import BackendExporter
from ..exporters.frontend import FrontendExporter

logger = logging.getLogger(__name__)

class ExportEngine:
    def __init__(self, config: ExportConfig):
        self.config = config
        self.backend_exporter = BackendExporter()
        self.frontend_exporter = FrontendExporter()

    def export(self, state: CompilerState) -> CompilerState:
        logger.info("Starting ExportEngine...")
        
        if not state.db_schema or not state.api_schema or not state.ui_schema:
            logger.error("Missing required schemas for export. Halting.")
            return state
            
        all_files: List[FileNode] = []
        
        # 1. Generate Backend Files
        all_files.extend(self.backend_exporter.export(state.db_schema, state.api_schema))
        
        # 2. Generate Frontend Files
        all_files.extend(self.frontend_exporter.export(state.ui_schema))
        
        # 3. Collision Detection
        file_map: Dict[str, FileNode] = {}
        for f in all_files:
            if f.path in file_map:
                logger.error(f"Collision detected: Multiple exporters generated {f.path}")
                state.is_valid = False
                state.validation_errors.append({"stage": "ExportEngine", "error": f"Path collision: {f.path}"})
                return state
            file_map[f.path] = f
            
        # 4. Manifest Generation
        manifest = ExportManifest(files=file_map)
        state.export_manifest = manifest
        
        # 5. Write to Disk (unless dry run)
        if self.config.dry_run:
            logger.info("Dry-run mode enabled. Skipping disk writes.")
        else:
            self._write_files(manifest)
            
        logger.info("ExportEngine completed successfully.")
        return state

    def _write_files(self, manifest: ExportManifest):
        output_dir = self.config.output_dir
        
        # Create output base dir
        os.makedirs(output_dir, exist_ok=True)
        
        for path, node in manifest.files.items():
            full_path = os.path.join(output_dir, path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            
            # Overwrite protection
            if os.path.exists(full_path) and not self.config.force_overwrite:
                with open(full_path, 'r') as f:
                    existing_content = f.read()
                    import hashlib
                    existing_hash = hashlib.sha256(existing_content.encode('utf-8')).hexdigest()
                    if existing_hash != node.hash:
                        logger.warning(f"File {full_path} has been manually modified. Skipping. Use force_overwrite=True to override.")
                        continue
                        
            with open(full_path, 'w') as f:
                f.write(node.content)
                
        # Write manifest file
        manifest_path = os.path.join(output_dir, ".compiler_manifest.json")
        with open(manifest_path, 'w') as f:
            f.write(manifest.model_dump_json(indent=2))
