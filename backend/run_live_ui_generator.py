import os
import sys
import logging
import json

sys.path.append(os.path.dirname(__file__))

from app.compiler.stages.ui_generator import UIGeneratorStage
from app.schemas.state import CompilerState
from app.schemas.architecture import SystemArchitecture, ArchEntity, ArchWorkflow, ArchPermission
from app.schemas.api import APISchema, APIEndpoint, APIField, APIMetadata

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
    metadata=APIMetadata(version="1.0")
)

def run():
    print("="*50)
    print("Running UI Generator...")
    print("="*50)
    
    stage = UIGeneratorStage()
    state = CompilerState(prompt="n/a", system_design=arch, api_schema=api)
    
    result = stage.execute(state)
    
    if result.is_valid and result.ui_schema:
        print("\n✅ UI Schema Generated & Validated Successfully!")
        print("\n--- JSON Schema ---")
        print(result.ui_schema.model_dump_json(indent=2))
    else:
        print("\n❌ UI Generation Failed.")
        print(json.dumps(result.validation_errors, indent=2))

if __name__ == "__main__":
    run()
