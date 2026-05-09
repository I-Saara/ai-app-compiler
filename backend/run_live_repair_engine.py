import os
import sys
import logging

sys.path.append(os.path.dirname(__file__))

from app.compiler.engine.pipeline import PipelineOrchestrator
from app.compiler.stages.base import PipelineStage
from app.schemas.state import CompilerState

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

class FlakyUIStage(PipelineStage):
    def __init__(self):
        self.call_count = 0
        
    def execute(self, state: CompilerState) -> CompilerState:
        self.call_count += 1
        if self.call_count == 1:
            logging.error("FlakyUIStage deliberately failing validation to trigger Repair Engine...")
            state.is_valid = False
            state.validation_errors.append({
                "stage": "FlakyUIStage", 
                "error": "UI Validation Failed: Component 'LoginForm' binds to non-existent API operation: 'login_user'"
            })
        else:
            logging.info("FlakyUIStage executing on retry...")
            # We must fetch the injected prompt
            import sys
            injected_prompt = getattr(sys.modules[self.__module__], 'SYSTEM_PROMPT', '')
            if "Component 'LoginForm' binds to non-existent API operation" in injected_prompt:
                logging.info("✨ Repair Prompt successfully intercepted by the stage! Simulating successful repair.")
                state.is_valid = True
        return state

# We need to set a module-level variable for the patcher
SYSTEM_PROMPT = "Generate UI"

def run():
    print("="*50)
    print("Running Repair Engine Simulation...")
    print("="*50)
    
    orchestrator = PipelineOrchestrator(stages=[FlakyUIStage()], max_repairs_per_stage=3)
    state = orchestrator.compile("Build a login app")
    
    if state.is_valid:
        print("\n✅ Pipeline completed successfully (after repair)!")
        print(f"Total repairs attempted: {len(state.repair_history)}")
        for trace in state.repair_history:
            print(f"\n--- Repair Trace [Attempt {trace.attempt_number}] ---")
            print(f"Stage: {trace.stage_name}")
            print(f"Error: {trace.error_message}")
            print(f"Succeeded: {trace.succeeded}")
            print(f"Injected Prompt Snippet:\n{trace.repair_prompt}")
    else:
        print("\n❌ Pipeline Failed.")

if __name__ == "__main__":
    run()
