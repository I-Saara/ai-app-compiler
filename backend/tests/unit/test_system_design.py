import pytest
import sys
import os
import networkx as nx
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))
from unittest.mock import MagicMock
from app.compiler.stages.system_design import SystemDesignStage
from app.schemas.state import CompilerState
from app.schemas.ir import IRSchema

@pytest.fixture
def dummy_ir():
    return IRSchema(
        entities=[], features=[], user_roles=["admin"], is_sufficient=True, assumptions=[], ambiguities=[]
    )

def test_valid_architecture_graph(dummy_ir):
    mock_client = MagicMock()
    mock_response = MagicMock()
    arch_json = """
    {
      "entities": [{"name": "User", "fields": ["id"], "relations": []}],
      "workflows": [{"id": "get_user", "reads_from": ["User"], "writes_to": []}],
      "permissions": [],
      "navigation": [],
      "modules": [{"name": "UserModule", "owns_entities": ["User"], "owns_workflows": ["get_user"]}]
    }
    """
    mock_response.text = arch_json
    mock_client.models.generate_content.return_value = mock_response
    
    stage = SystemDesignStage(client=mock_client)
    state = CompilerState(prompt="Make an app", ir=dummy_ir)
    result = stage.execute(state)
    
    assert result.is_valid is True
    assert result.system_design is not None
    assert result.dependency_graph is not None

def test_dangling_reference(dummy_ir):
    mock_client = MagicMock()
    mock_response = MagicMock()
    arch_json = """
    {
      "entities": [{"name": "User", "fields": ["id"], "relations": []}],
      "workflows": [{"id": "get_user", "reads_from": ["Profile"], "writes_to": []}],
      "permissions": [],
      "navigation": [],
      "modules": [{"name": "UserModule", "owns_entities": ["User"], "owns_workflows": ["get_user"]}]
    }
    """
    mock_response.text = arch_json
    mock_client.models.generate_content.return_value = mock_response
    
    stage = SystemDesignStage(client=mock_client)
    state = CompilerState(prompt="Make an app", ir=dummy_ir)
    result = stage.execute(state)
    
    assert result.is_valid is False
    assert "dangling entity: Profile" in result.validation_errors[0]["error"]

def test_orphan_node(dummy_ir):
    mock_client = MagicMock()
    mock_response = MagicMock()
    arch_json = """
    {
      "entities": [{"name": "AdminSettings", "fields": ["id"], "relations": []}],
      "workflows": [],
      "permissions": [],
      "navigation": [],
      "modules": []
    }
    """
    mock_response.text = arch_json
    mock_client.models.generate_content.return_value = mock_response
    
    stage = SystemDesignStage(client=mock_client)
    state = CompilerState(prompt="Make an app", ir=dummy_ir)
    result = stage.execute(state)
    
    assert result.is_valid is False
    assert "Orphan nodes detected" in result.validation_errors[0]["error"]

def test_circular_module_dependency(dummy_ir):
    mock_client = MagicMock()
    mock_response = MagicMock()
    arch_json = """
    {
      "entities": [
          {"name": "User", "fields": ["id"], "relations": []},
          {"name": "Order", "fields": ["id"], "relations": []}
      ],
      "workflows": [
          {"id": "create_order", "reads_from": [], "writes_to": ["Order"]},
          {"id": "get_user_order", "reads_from": ["User"], "writes_to": []}
      ],
      "permissions": [],
      "navigation": [],
      "modules": [
          {"name": "UserModule", "owns_entities": ["User"], "owns_workflows": ["create_order"]},
          {"name": "OrderModule", "owns_entities": ["Order"], "owns_workflows": ["get_user_order"]}
      ]
    }
    """
    mock_response.text = arch_json
    mock_client.models.generate_content.return_value = mock_response
    
    stage = SystemDesignStage(client=mock_client)
    state = CompilerState(prompt="Make an app", ir=dummy_ir)
    result = stage.execute(state)
    
    assert result.is_valid is False
    assert "Circular module dependencies detected" in result.validation_errors[0]["error"]
