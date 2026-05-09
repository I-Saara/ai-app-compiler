from abc import ABC, abstractmethod
from ...schemas.state import CompilerState

class PipelineStage(ABC):
    """
    Base contract for all compiler stages.
    """
    
    @abstractmethod
    def execute(self, state: CompilerState) -> CompilerState:
        """
        Executes the stage logic and returns an updated CompilerState.
        
        Args:
            state (CompilerState): The current state of the pipeline.
            
        Returns:
            CompilerState: The new state with this stage's output populated.
        """
        pass
