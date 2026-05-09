import logging
import sys
from typing import Any
from ...schemas.state import CompilerState
from ...schemas.repair import RepairTrace
from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

class RepairEngine:
    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries

    def attempt_repair(self, state: CompilerState, stage_instance: Any) -> CompilerState:
        """
        Attempts to surgically repair a failing stage by catching the last validation error,
        constructing a localized repair prompt, and re-invoking the LLM specifically for that stage.
        """
        stage_name = stage_instance.__class__.__name__
        logger.info(f"Repair Engine engaged for stage: {stage_name}")

        # Extract the specific validation error that caused the failure
        if not state.validation_errors:
            logger.error("No validation errors found in state. Cannot repair.")
            return state
            
        last_error = state.validation_errors[-1]
        error_msg = last_error.get("error", "Unknown validation failure")
        
        attempt_count = sum(1 for r in state.repair_history if r.stage_name == stage_name)
        
        while attempt_count < self.max_retries and not state.is_valid:
            attempt_count += 1
            logger.info(f"--- Repair Attempt {attempt_count}/{self.max_retries} for {stage_name} ---")
            
            # Construct localized repair prompt
            repair_prompt = (
                f"You are the Repair Engine. Your previous output for the {stage_name} failed strict validation.\n"
                f"CRITICAL ERROR:\n{error_msg}\n\n"
                "INSTRUCTIONS: Analyze the error and upstream dependencies. Regenerate ONLY the fully corrected JSON schema for this stage. "
                "Do NOT add new entities unless instructed to resolve missing junction tables or missing bindings. Ensure absolute determinism."
            )
            
            # Temporarily hack the stage's system instruction to append the repair context
            # We override the generate_content call natively if it's our standard PipelineStage format
            try:
                # Clear the error flag for the retry
                state.is_valid = True
                
                # Re-run the stage but with the repair prompt acting as context wrapper
                # For a true surgical approach, we would inject this directly into _call_llm, 
                # but since we structured _call_llm to accept generic args, we can wrap the execution.
                
                # We do this by temporarily overriding the system prompt if using genai client directly
                # To keep it generic across stages, we can execute the stage normally, but append the repair instruction
                # to the downstream context if we passed it in state. But since state doesn't pass downstream context,
                # we'll use a known trick: the PipelineStage's _call_llm takes the upstream JSON. We can inject it there.
                
                # Wait, the easiest deterministic way for our architecture:
                # We actually re-invoke `stage_instance.execute(state)` but we need the LLM to see the repair prompt.
                # Let's dynamically patch the stage's SYSTEM_PROMPT.
                original_prompt = getattr(sys.modules[stage_instance.__module__], 'SYSTEM_PROMPT', '')
                patched_prompt = original_prompt + "\n\n" + repair_prompt
                setattr(sys.modules[stage_instance.__module__], 'SYSTEM_PROMPT', patched_prompt)
                
                # Re-run
                state = stage_instance.execute(state)
                
                # Restore original
                setattr(sys.modules[stage_instance.__module__], 'SYSTEM_PROMPT', original_prompt)
                
                # Record trace
                trace = RepairTrace(
                    stage_name=stage_name,
                    error_message=error_msg,
                    repair_prompt=repair_prompt,
                    succeeded=state.is_valid,
                    attempt_number=attempt_count
                )
                state.repair_history.append(trace)
                
                if state.is_valid:
                    logger.info(f"✅ Repair successful on attempt {attempt_count}!")
                    # Clear the specific error since we fixed it
                    state.validation_errors.pop()
                    break
                else:
                    # Capture new error for next loop
                    error_msg = state.validation_errors[-1].get("error", "Unknown")
                    logger.warning(f"Repair attempt {attempt_count} failed with new error: {error_msg}")
                    
            except Exception as e:
                logger.error(f"Repair engine execution failed: {str(e)}")
                state.is_valid = False
                break

        if not state.is_valid:
            logger.error(f"❌ Repair Engine exhausted all {self.max_retries} retries for {stage_name}. Compilation halted.")
            
        return state
