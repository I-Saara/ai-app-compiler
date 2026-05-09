from pydantic import BaseModel, Field
from typing import List

class Entity(BaseModel):
    name: str = Field(..., description="Name of the core entity (e.g., User, Product, Order)")
    attributes: List[str] = Field(..., description="List of fields/attributes belonging to this entity")

class Feature(BaseModel):
    name: str = Field(..., description="Short name of the feature")
    description: str = Field(..., description="Detailed description of what the feature does")
    requires_auth: bool = Field(..., description="Whether this feature requires user authentication")

class Assumption(BaseModel):
    feature_or_entity: str = Field(..., description="The component this assumption applies to")
    assumption_made: str = Field(..., description="What was assumed")
    reasoning: str = Field(..., description="Why this assumption was made based on context")

class Ambiguity(BaseModel):
    topic: str = Field(..., description="The topic that is unclear")
    question_for_user: str = Field(..., description="A direct question to ask the user to resolve this")
    suggested_resolution: str = Field(..., description="A proposed default resolution if the user doesn't care")

class IRSchema(BaseModel):
    entities: List[Entity] = Field(..., description="Extracted database entities")
    features: List[Feature] = Field(..., description="Extracted application features")
    user_roles: List[str] = Field(..., description="Extracted user roles (e.g., admin, guest)")
    assumptions: List[Assumption] = Field(..., description="Assumptions made by the compiler")
    ambiguities: List[Ambiguity] = Field(..., description="Ambiguities that might need user clarification")
    is_sufficient: bool = Field(..., description="True if the prompt has enough detail to proceed to system design. False if critical ambiguities exist.")
