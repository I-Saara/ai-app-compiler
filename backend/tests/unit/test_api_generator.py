import pytest
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))
from app.compiler.validators.api_validator import to_snake_case, normalize_and_validate_api
from app.schemas.api import APISchema, APIEndpoint, APIField, APIMetadata
from app.schemas.db import DBSchema, DBTable, DBColumn
from app.schemas.architecture import SystemArchitecture, ArchPermission
from app.compiler.executors.dynamic_fastapi import DynamicFastAPIBuilder

def get_dummy_arch(roles):
    return SystemArchitecture(
        entities=[], workflows=[], permissions=[ArchPermission(role=r, allowed_workflows=["get_users"]) for r in roles], navigation=[], modules=[]
    )

def get_dummy_db(cols):
    db_cols = [DBColumn(name=c, type="String", primary_key=False, nullable=False, unique=False, index=False, foreign_key=None) for c in cols]
    return DBSchema(
        tables=[DBTable(name="User", columns=db_cols, constraints=[], relationships=[])],
        metadata=None
    )

def test_to_snake_case_api():
    assert to_snake_case("getUsers") == "get_users"
    assert to_snake_case("ListAll_Users") == "list_all_users"

def test_normalize_and_validate_api_success():
    arch = get_dummy_arch(["admin"])
    db = get_dummy_db(["id", "email"])
    
    api = APISchema(
        endpoints=[
            APIEndpoint(
                operation_id="getUsers",
                method="GET",
                path="/users",
                crud_operation="list",
                depends_on_table="User",
                required_role="admin",
                query_parameters=[],
                request_schema=[],
                response_schema=[APIField(name="email", type="String", required=True)]
            )
        ],
        metadata=APIMetadata(version="1.0.0")
    )
    
    validated = normalize_and_validate_api(api, db, arch)
    assert validated.endpoints[0].operation_id == "get_users"
    assert validated.endpoints[0].response_schema[0].name == "email"

def test_duplicate_routes():
    arch = get_dummy_arch([])
    db = get_dummy_db([])
    
    api = APISchema(
        endpoints=[
            APIEndpoint(operation_id="a", method="GET", path="/users", crud_operation="list", depends_on_table="User", required_role=None, query_parameters=[], request_schema=[], response_schema=[]),
            APIEndpoint(operation_id="b", method="GET", path="/users", crud_operation="read", depends_on_table="User", required_role=None, query_parameters=[], request_schema=[], response_schema=[])
        ],
        metadata=APIMetadata(version="1.0.0")
    )
    
    with pytest.raises(ValueError, match="Duplicate route detected: GET /users"):
        normalize_and_validate_api(api, db, arch)

def test_invalid_field_consistency():
    arch = get_dummy_arch([])
    db = get_dummy_db(["id"])
    
    api = APISchema(
        endpoints=[
            APIEndpoint(
                operation_id="create_user",
                method="POST",
                path="/users",
                crud_operation="create",
                depends_on_table="User",
                required_role=None,
                query_parameters=[],
                request_schema=[APIField(name="non_existent_field", type="String", required=True)],
                response_schema=[]
            )
        ],
        metadata=APIMetadata(version="1.0.0")
    )
    
    with pytest.raises(ValueError, match="does not exist in table"):
        normalize_and_validate_api(api, db, arch)

def test_dynamic_fastapi():
    api = APISchema(
        endpoints=[
            APIEndpoint(
                operation_id="create_user",
                method="POST",
                path="/users",
                crud_operation="create",
                depends_on_table="User",
                required_role=None,
                query_parameters=[],
                request_schema=[APIField(name="email", type="String", required=True)],
                response_schema=[APIField(name="id", type="Integer", required=True)]
            )
        ],
        metadata=APIMetadata(version="1.0.0")
    )
    
    builder = DynamicFastAPIBuilder(api)
    app = builder.build()
    
    openapi = app.openapi()
    assert "paths" in openapi
    assert "/users" in openapi["paths"]
    assert "post" in openapi["paths"]["/users"]
    assert openapi["paths"]["/users"]["post"]["operationId"] == "create_user"
