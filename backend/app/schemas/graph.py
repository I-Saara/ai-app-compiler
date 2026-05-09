from pydantic import BaseModel, Field
from typing import List

class Node(BaseModel):
    id: str = Field(..., description="Unique identifier for the node (e.g., DB_User, API_POST_Users)")
    layer: str = Field(..., description="Layer type: UI, API, DB, AUTH")
    type: str = Field(..., description="Specific type of node")

class Edge(BaseModel):
    source: str = Field(..., description="Source node ID")
    target: str = Field(..., description="Target node ID")
    relationship: str = Field(..., description="Type of relationship (e.g., depends_on, reads_from, writes_to)")

class DependencyGraph(BaseModel):
    nodes: List[Node]
    edges: List[Edge]
