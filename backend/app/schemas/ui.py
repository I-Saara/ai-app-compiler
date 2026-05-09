from pydantic import BaseModel, Field
from typing import List, Optional, Literal

class UIField(BaseModel):
    name: str = Field(..., description="Field name, snake_case")
    label: str = Field(..., description="Human readable label")
    input_type: Literal["text", "number", "email", "password", "checkbox", "select", "date"]
    required: bool

class UIComponent(BaseModel):
    id: str = Field(..., description="Unique ID for component, PascalCase")
    type: Literal["Form", "Table", "Card", "Modal", "List", "DetailView"]
    binds_to_api: Optional[str] = Field(description="The operation_id from APISchema this component binds to")
    fields: List[UIField] = Field(description="Fields or columns rendered in this component")

class UIPage(BaseModel):
    route: str = Field(..., description="Frontend route, e.g., /dashboard")
    title: str = Field(..., description="Page title")
    requires_auth: bool
    components: List[str] = Field(description="List of UIComponent IDs rendered on this page")

class UIMetadata(BaseModel):
    theme: Literal["light", "dark", "system"]

class UISchema(BaseModel):
    components: List[UIComponent]
    pages: List[UIPage]
    metadata: UIMetadata
