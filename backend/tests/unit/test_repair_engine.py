import pytest
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))
from unittest.mock import MagicMock
from app.compiler.engine.repair_engine import RepairEngine
from app.schemas.state import CompilerState
from app.compiler.stages.base import PipelineStage

class MockFailingStage(PipelineStage):
    def __init__(self):
        self.call_count = 0

    def execute(self, state: CompilerState) -> CompilerState:
        self.call_count += 1
        if self.call_count == 1:
            state.is_valid = False
            state.validation_errors.append({"stage": "MockFailingStage", "error": "Mock Validation Failure: Missing User.email"})
        else:
            # Simulate a successful repair on the second attempt
            import sys
            current_prompt = getattr(sys.modules[self.__module__], 'SYSTEM_PROMPT', '')
            if "Mock Validation Failure" in current_prompt:
                state.is_valid = True
        return state

SYSTEM_PROMPT = "Original System Prompt"

def test_repair_engine_success():
    stage = MockFailingStage()
    state = CompilerState(prompt="test")
    state = stage.execute(state)
    
    assert state.is_valid is False
    assert len(state.validation_errors) == 1
    
    engine = RepairEngine(max_retries=3)
    state = engine.attempt_repair(state, stage)
    
    assert state.is_valid is True
    assert len(state.repair_history) == 1
    assert state.repair_history[0].succeeded is True
    assert state.repair_history[0].attempt_number == 1
    assert "Missing User.email" in state.repair_history[0].repair_prompt
    assert len(state.validation_errors) == 0

def test_repair_engine_failure():
    class AlwaysFailingStage(PipelineStage):
        def execute(self, state: CompilerState) -> CompilerState:
            state.is_valid = False
            state.validation_errors.append({"stage": "AlwaysFailingStage", "error": "Fatal Error"})
            return state

    stage = AlwaysFailingStage()
    state = CompilerState(prompt="test")
    state = stage.execute(state)
    
    engine = RepairEngine(max_retries=2)
    state = engine.attempt_repair(state, stage)
    
    assert state.is_valid is False
    assert len(state.repair_history) == 2
    assert state.repair_history[0].succeeded is False
    assert state.repair_history[1].succeeded is False
