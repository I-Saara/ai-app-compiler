from pydantic import BaseModel, Field
from typing import List, Optional, Literal

class ArchRelation(BaseModel):
    target_entity: str = Field(..., description="Name of the target ArchEntity")
    type: Literal["one_to_one", "one_to_many", "many_to_one", "many_to_many"]
    back_populates: Optional[str] = Field(description="The name of the field on the target entity that back-populates this relation.")

class ArchEntity(BaseModel):
    name: str = Field(..., description="Entity name, PascalCase")
    fields: List[str] = Field(..., description="List of simple field names, snake_case")
    relations: List[ArchRelation]

class ArchWorkflow(BaseModel):
    id: str = Field(..., description="Unique ID for workflow, e.g., create_user")
    reads_from: List[str] = Field(description="Entities this workflow reads")
    writes_to: List[str] = Field(description="Entities this workflow writes")

class ArchPermission(BaseModel):
    role: str = Field(..., description="The user role (must match a role from IR)")
    allowed_workflows: List[str] = Field(..., description="Workflows this role can execute")

class ArchNavigation(BaseModel):
    route_path: str = Field(..., description="Frontend route path")
    bound_workflows: List[str] = Field(description="Workflows executed on this route")

class ArchModule(BaseModel):
    name: str = Field(..., description="Module name, e.g., AuthModule")
    owns_entities: List[str]
    owns_workflows: List[str]

class SystemArchitecture(BaseModel):
    entities: List[ArchEntity]
    workflows: List[ArchWorkflow]
    permissions: List[ArchPermission]
    navigation: List[ArchNavigation]
    modules: List[ArchModule]
