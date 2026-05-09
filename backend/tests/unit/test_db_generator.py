import pytest
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))
from app.compiler.validators.db_validator import to_snake_case, normalize_and_validate_db
from app.schemas.db import DBSchema, DBTable, DBColumn, DBRelationship, DBMetadata
from app.compiler.executors.dynamic_sqlalchemy import DynamicModelBuilder
from sqlalchemy import create_engine

def test_to_snake_case():
    assert to_snake_case("CustomerID") == "customer_id"
    assert to_snake_case("customer_id") == "customer_id"
    assert to_snake_case("createdAt") == "created_at"
    assert to_snake_case("IsActiveUser") == "is_active_user"
    assert to_snake_case("paymentID") == "payment_id"

def test_normalize_and_validate_db_success():
    schema = DBSchema(
        tables=[
            DBTable(
                name="User",
                columns=[
                    DBColumn(name="ID", type="Integer", primary_key=True, nullable=False, unique=False, index=False, foreign_key=None),
                    DBColumn(name="EmailAddress", type="String", primary_key=False, nullable=False, unique=False, index=False, foreign_key=None)
                ],
                constraints=[],
                relationships=[]
            )
        ],
        metadata=None
    )
    validated = normalize_and_validate_db(schema)
    assert validated.tables[0].columns[0].name == "id"
    assert validated.tables[0].columns[1].name == "email_address"
    assert validated.metadata.schema_hash is not None

def test_invalid_foreign_key():
    schema = DBSchema(
        tables=[
            DBTable(
                name="Post",
                columns=[
                    DBColumn(name="id", type="Integer", primary_key=True, nullable=False, unique=False, index=False, foreign_key=None),
                    DBColumn(name="user_id", type="Integer", primary_key=False, nullable=False, unique=False, index=False, foreign_key="NonExistentTable.id")
                ],
                constraints=[],
                relationships=[]
            )
        ],
        metadata=None
    )
    with pytest.raises(ValueError, match="Invalid foreign key"):
        normalize_and_validate_db(schema)

def test_dynamic_sqlalchemy_execution():
    schema = DBSchema(
        tables=[
            DBTable(
                name="User",
                columns=[
                    DBColumn(name="id", type="Integer", primary_key=True, nullable=False, unique=False, index=False, foreign_key=None),
                    DBColumn(name="email", type="String", primary_key=False, nullable=False, unique=True, index=False, foreign_key=None)
                ],
                constraints=[],
                relationships=[]
            )
        ],
        metadata=None
    )
    builder = DynamicModelBuilder(schema)
    Base, models = builder.build()
    
    assert "User" in models
    
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
