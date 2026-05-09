from pydantic import BaseModel, Field
from typing import List, Optional, Literal

class DBRelationship(BaseModel):
    target_table: str = Field(..., description="Name of the target table, PascalCase")
    type: Literal["one_to_one", "one_to_many", "many_to_one", "many_to_many"]
    back_populates: Optional[str] = Field(description="Back populates field")
    foreign_key_column: Optional[str] = Field(description="The column that holds the foreign key, if applicable")

class DBColumn(BaseModel):
    name: str = Field(..., description="Column name, must be snake_case")
    type: Literal["String", "Integer", "Float", "Boolean", "DateTime"] = Field(..., description="Dialect-agnostic core type")
    primary_key: bool
    nullable: bool
    unique: bool
    index: bool
    foreign_key: Optional[str] = Field(description="Format: <table_name>.<column_name>")

class DBConstraint(BaseModel):
    name: str
    type: Literal["unique", "check"]
    fields: List[str]

class DBTable(BaseModel):
    name: str = Field(..., description="Table name, PascalCase")
    columns: List[DBColumn]
    constraints: List[DBConstraint]
    relationships: List[DBRelationship]

class DBMetadata(BaseModel):
    schema_hash: str = Field(..., description="Deterministic hash of the tables for versioning")

class DBSchema(BaseModel):
    tables: List[DBTable]
    metadata: Optional[DBMetadata] = Field(description="Metadata block")
