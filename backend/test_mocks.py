import sys
from app.compiler.engine.pipeline import PipelineOrchestrator
from app.schemas.state import CompilerState
from app.compiler.stages.intent_extraction import IntentExtractionStage
from app.compiler.stages.system_design import SystemDesignStage
from app.compiler.stages.db_generator import DBGeneratorStage
from app.compiler.stages.api_generator import APIGeneratorStage
from app.compiler.stages.ui_generator import UIGeneratorStage

# Force them to fail so they use the mock engines
class DummyClient:
    class DummyModels:
        def generate_content(self, *args, **kwargs):
            raise Exception("429 RESOURCE_EXHAUSTED")
    models = DummyModels()

state = CompilerState(prompt="test", session_id="test")

state = IntentExtractionStage(client=DummyClient()).execute(state)
print("Intent:", state.is_valid)

state = SystemDesignStage(client=DummyClient()).execute(state)
print("Arch:", state.is_valid)

state = DBGeneratorStage(client=DummyClient()).execute(state)
print("DB:", state.is_valid)

state = APIGeneratorStage(client=DummyClient()).execute(state)
print("API:", state.is_valid)

state = UIGeneratorStage(client=DummyClient()).execute(state)
print("UI:", state.is_valid)

