import pytest
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))
from app.compiler.validators.ui_validator import validate_ui
from app.schemas.ui import UISchema, UIPage, UIComponent, UIField, UIMetadata
from app.schemas.api import APISchema, APIEndpoint, APIField, APIMetadata

def test_validate_ui_success():
    api_schema = APISchema(
        endpoints=[
            APIEndpoint(
                operation_id="create_user",
                method="POST", path="/users", crud_operation="create", depends_on_table="User", required_role=None,
                query_parameters=[], response_schema=[],
                request_schema=[APIField(name="email", type="String", required=True)]
            )
        ],
        metadata=APIMetadata(version="1.0.0")
    )

    ui_schema = UISchema(
        components=[
            UIComponent(
                id="CreateUserForm", type="Form", binds_to_api="create_user",
                fields=[UIField(name="email", label="Email Address", input_type="email", required=True)]
            )
        ],
        pages=[
            UIPage(route="/signup", title="Sign Up", requires_auth=False, components=["CreateUserForm"])
        ],
        metadata=UIMetadata(theme="light")
    )
    
    validated = validate_ui(ui_schema, api_schema)
    assert validated.components[0].id == "CreateUserForm"

def test_validate_ui_missing_api_binding():
    api_schema = APISchema(endpoints=[], metadata=APIMetadata(version="1.0"))
    
    ui_schema = UISchema(
        components=[
            UIComponent(id="Form", type="Form", binds_to_api="non_existent", fields=[])
        ],
        pages=[],
        metadata=UIMetadata(theme="light")
    )
    
    with pytest.raises(ValueError, match="binds to non-existent API operation"):
        validate_ui(ui_schema, api_schema)

def test_validate_ui_missing_required_form_field():
    api_schema = APISchema(
        endpoints=[
            APIEndpoint(
                operation_id="create_user", method="POST", path="/users", crud_operation="create", depends_on_table="User", required_role=None, query_parameters=[], response_schema=[],
                request_schema=[APIField(name="email", type="String", required=True)]
            )
        ],
        metadata=APIMetadata(version="1.0")
    )
    
    ui_schema = UISchema(
        components=[
            UIComponent(
                id="CreateUserForm", type="Form", binds_to_api="create_user",
                fields=[] # Missing the email field
            )
        ],
        pages=[],
        metadata=UIMetadata(theme="light")
    )
    
    with pytest.raises(ValueError, match="is missing required API fields"):
        validate_ui(ui_schema, api_schema)
