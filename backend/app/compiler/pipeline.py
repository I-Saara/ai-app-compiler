from typing import List
from ..schemas.state import CompilerState
from .stages.base import PipelineStage

class CompilerPipeline:
    """
    Coordinator for executing the deterministic compiler pipeline.
    """
    def __init__(self, stages: List[PipelineStage] = None):
        self.stages = stages or []
        
    def run(self, initial_prompt: str) -> CompilerState:
        """
        Executes all stages in sequence.
        """
        state = CompilerState(prompt=initial_prompt)
        
        for stage in self.stages:
            try:
                state = stage.execute(state)
                if not state.is_valid and state.validation_errors:
                    # In a real run, the repair engine takes over here.
                    pass
            except Exception as e:
                state.validation_errors.append({"error": str(e), "stage": stage.__class__.__name__})
                state.is_valid = False
                break
                
        return state
