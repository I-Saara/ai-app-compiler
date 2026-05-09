import pytest
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))
from app.compiler.engine.export_engine import ExportEngine
from app.schemas.export import ExportConfig
from app.schemas.state import CompilerState
from app.schemas.db import DBSchema, DBTable, DBColumn
from app.schemas.api import APISchema, APIEndpoint, APIField, APIMetadata
from app.schemas.ui import UISchema, UIPage, UIComponent, UIField, UIMetadata

@pytest.fixture
def dummy_state():
    db = DBSchema(
        tables=[DBTable(name="User", columns=[DBColumn(name="id", type="Integer", primary_key=True, nullable=False, unique=False, index=False, foreign_key=None)], constraints=[], relationships=[])],
        metadata=None
    )
    api = APISchema(
        endpoints=[APIEndpoint(operation_id="get_user", method="GET", path="/users", crud_operation="read", depends_on_table="User", required_role=None, query_parameters=[], request_schema=[], response_schema=[])],
        metadata=APIMetadata(version="1.0")
    )
    ui = UISchema(
        components=[UIComponent(id="UserList", type="List", binds_to_api="get_user", fields=[])],
        pages=[UIPage(route="/dashboard", title="Dash", requires_auth=False, components=["UserList"])],
        metadata=UIMetadata(theme="light")
    )
    return CompilerState(prompt="test", db_schema=db, api_schema=api, ui_schema=ui)

def test_export_engine_dry_run(dummy_state):
    config = ExportConfig(output_dir="/tmp/dummy", dry_run=True)
    engine = ExportEngine(config=config)
    
    state = engine.export(dummy_state)
    
    assert state.is_valid is True
    assert state.export_manifest is not None
    
    files = state.export_manifest.files
    assert "backend/app/models.py" in files
    assert "backend/app/api.py" in files
    assert "frontend/src/components/UserList.tsx" in files
    assert "frontend/src/pages/Dashboard.tsx" in files
    
    # Check string interpolation
    assert "class User(Base):" in files["backend/app/models.py"].content
    assert "function UserList()" in files["frontend/src/components/UserList.tsx"].content
