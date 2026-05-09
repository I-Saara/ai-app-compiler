import logging
import sys
from typing import List, Type
from ...schemas.state import CompilerState
from ..stages.base import PipelineStage
from .repair_engine import RepairEngine

logger = logging.getLogger(__name__)

class PipelineOrchestrator:
    def __init__(self, stages: List[PipelineStage], max_repairs_per_stage: int = 3):
        self.stages = stages
        self.repair_engine = RepairEngine(max_retries=max_repairs_per_stage)

    def compile(self, initial_prompt: str) -> CompilerState:
        import time
        state = CompilerState(prompt=initial_prompt)
        logger.info(f"Starting Compiler Pipeline with {len(self.stages)} stages.")
        
        state.metadata["execution_times_ms"] = {}

        for stage in self.stages:
            stage_name = stage.__class__.__name__
            logger.info(f"Executing >> {stage_name}")
            
            start_time = time.perf_counter()
            # Execute the stage
            state = stage.execute(state)
            end_time = time.perf_counter()
            
            latency_ms = round((end_time - start_time) * 1000, 2)
            state.metadata["execution_times_ms"][stage_name] = latency_ms

            # Fault Recovery Routing
            if not state.is_valid:
                error_msg = state.validation_errors[-1].get("error", "") if state.validation_errors else ""
                # Detect API errors (Quota, Auth, Server, Not Found) to avoid infinite repair loops
                is_api_error = any(code in error_msg for code in ["429", "403", "404", "503", "500", "PERMISSION_DENIED", "RESOURCE_EXHAUSTED", "NOT_FOUND", "UNAVAILABLE"])
                
                if is_api_error:
                    logger.error(f"Critical API error hit at {stage_name}. Halting without repair.")
                    return state

                logger.warning(f"Stage {stage_name} validation failed! Routing to Repair Engine...")
                state = self.repair_engine.attempt_repair(state, stage)
                
                # If Repair Engine couldn't fix it, halt compilation
                if not state.is_valid:
                    logger.error(f"Pipeline halted at {stage_name} due to unrecoverable validation error.")
                    return state

        logger.info("✅ Pipeline execution completed successfully across all stages.")
        return state
