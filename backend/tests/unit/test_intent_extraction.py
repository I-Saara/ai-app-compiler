import pytest
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))
from unittest.mock import MagicMock
from app.compiler.stages.intent_extraction import IntentExtractionStage
from app.schemas.state import CompilerState

def test_valid_extraction():
    mock_client = MagicMock()
    mock_response = MagicMock()
    # Mocking a valid JSON string that matches IRSchema
    mock_response.text = '{"entities": [{"name": "User", "attributes": ["id"]}], "features": [], "user_roles": [], "assumptions": [], "ambiguities": [], "is_sufficient": true}'
    mock_client.models.generate_content.return_value = mock_response
    
    stage = IntentExtractionStage(client=mock_client)
    state = CompilerState(prompt="Make a user app")
    
    result_state = stage.execute(state)
    
    assert result_state.ir is not None
    assert result_state.ir.entities[0].name == "User"
    assert result_state.is_valid is True
    assert len(result_state.validation_errors) == 0

def test_insufficient_prompt():
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = '{"entities": [], "features": [], "user_roles": [], "assumptions": [], "ambiguities": [{"topic": "DB", "question_for_user": "What DB?", "suggested_resolution": "Postgres"}], "is_sufficient": false}'
    mock_client.models.generate_content.return_value = mock_response
    
    stage = IntentExtractionStage(client=mock_client)
    state = CompilerState(prompt="Make an app")
    
    result_state = stage.execute(state)
    
    assert result_state.ir is not None
    assert result_state.is_valid is False
    assert len(result_state.validation_errors) == 1
    assert "ambiguities" in result_state.validation_errors[0]

def test_llm_failure_retry():
    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = Exception("API Error")
    
    # Tenacity uses monkeypatching to disable retries in tests, but we'll let it retry 3 times since it's an end-to-end unit test
    stage = IntentExtractionStage(client=mock_client)
    state = CompilerState(prompt="Make an app")
    
    result_state = stage.execute(state)
    
    assert result_state.ir is None
    assert result_state.is_valid is False
    assert len(result_state.validation_errors) == 1
    assert "Failed to extract intent" in result_state.validation_errors[0]["error"]
    assert mock_client.models.generate_content.call_count == 3
