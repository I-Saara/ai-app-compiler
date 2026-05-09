from pydantic import BaseModel, Field
from typing import List, Optional, Literal

class APIField(BaseModel):
    name: str = Field(..., description="Field name, snake_case")
    type: Literal["String", "Integer", "Float", "Boolean", "DateTime"]
    required: bool

class APIQueryParam(BaseModel):
    name: str = Field(..., description="Parameter name, snake_case")
    type: Literal["String", "Integer", "Float", "Boolean"]
    required: bool

class APIEndpoint(BaseModel):
    operation_id: str = Field(..., description="Normalized ID, e.g., get_user")
    method: Literal["GET", "POST", "PUT", "DELETE", "PATCH"]
    path: str = Field(..., description="RESTful path, e.g., /users/{user_id}")
    crud_operation: Literal["create", "read", "update", "delete", "list"]
    depends_on_table: str = Field(..., description="Primary DB table this endpoint acts on, PascalCase")
    required_role: Optional[str] = Field(description="Auth role required, if any")
    
    query_parameters: List[APIQueryParam] = Field(description="Query parameters")
    request_schema: List[APIField] = Field(description="Fields expected in the JSON body")
    response_schema: List[APIField] = Field(description="Fields returned in the JSON response")

class APIMetadata(BaseModel):
    version: str

class APISchema(BaseModel):
    endpoints: List[APIEndpoint]
    metadata: APIMetadata
