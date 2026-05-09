import os
import sys
import logging
import json

sys.path.append(os.path.dirname(__file__))

from app.compiler.stages.api_generator import APIGeneratorStage
from app.schemas.state import CompilerState
from app.schemas.architecture import SystemArchitecture, ArchEntity, ArchWorkflow, ArchPermission
from app.schemas.db import DBSchema, DBTable, DBColumn
from app.compiler.executors.dynamic_fastapi import DynamicFastAPIBuilder

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

if not os.environ.get("GEMINI_API_KEY"):
    print("❌ ERROR: GEMINI_API_KEY environment variable is not set. The LLM client cannot be initialized.")
    print("Please run: export GEMINI_API_KEY='your_api_key' before running this script.")
    sys.exit(1)

arch = SystemArchitecture(
    entities=[],
    workflows=[ArchWorkflow(id="create_user", reads_from=[], writes_to=["User"])],
    permissions=[ArchPermission(role="admin", allowed_workflows=["create_user"])],
    navigation=[],
    modules=[]
)

db = DBSchema(
    tables=[
        DBTable(name="User", columns=[
            DBColumn(name="id", type="Integer", primary_key=True, nullable=False, unique=False, index=False, foreign_key=None),
            DBColumn(name="email", type="String", primary_key=False, nullable=False, unique=False, index=False, foreign_key=None)
        ], constraints=[], relationships=[])
    ],
    metadata=None
)

def run():
    print("="*50)
    print("Running API Generator...")
    print("="*50)
    
    stage = APIGeneratorStage()
    state = CompilerState(prompt="n/a", system_design=arch, db_schema=db)
    
    result = stage.execute(state)
    
    if result.is_valid and result.api_schema:
        print("\n✅ API Schema Generated & Validated Successfully!")
        print("\n--- JSON Schema ---")
        print(result.api_schema.model_dump_json(indent=2))
        
        print("\n--- Testing FastAPI Dynamic Compilation ---")
        builder = DynamicFastAPIBuilder(result.api_schema)
        app = builder.build()
        
        openapi_spec = app.openapi()
        print("\n✅ OpenAPI Spec successfully generated from Pydantic models!")
        print(json.dumps(openapi_spec['paths'], indent=2))
    else:
        print("\n❌ API Generation Failed.")
        print(json.dumps(result.validation_errors, indent=2))

if __name__ == "__main__":
    run()
