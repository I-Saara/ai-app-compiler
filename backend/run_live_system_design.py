import os
import sys
import logging
import json

sys.path.append(os.path.dirname(__file__))

from app.compiler.stages.system_design import SystemDesignStage
from app.schemas.state import CompilerState
from app.schemas.ir import IRSchema, Entity, Feature

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

if not os.environ.get("GEMINI_API_KEY"):
    print("❌ ERROR: GEMINI_API_KEY environment variable is not set. The LLM client cannot be initialized.")
    print("Please run: export GEMINI_API_KEY='your_api_key' before running this script.")
    sys.exit(1)

# Mock a validated IR to pass into the System Design Stage
dummy_ir = IRSchema(
    entities=[
        Entity(name="User", attributes=["id", "email", "role"]),
        Entity(name="Post", attributes=["id", "title", "content", "author_id"])
    ],
    features=[
        Feature(name="Authentication", description="Login and register", requires_auth=False),
        Feature(name="Blogging", description="Create and view posts", requires_auth=True)
    ],
    user_roles=["author", "reader"],
    assumptions=[],
    ambiguities=[],
    is_sufficient=True
)

def run():
    print("="*50)
    print("Running System Design Expansion...")
    print("="*50)
    
    stage = SystemDesignStage()
    state = CompilerState(prompt="Build a blog", ir=dummy_ir)
    
    result = stage.execute(state)
    
    if result.is_valid and result.system_design:
        print("\n✅ System Design Architecture Generated Successfully!")
        
        print("\n--- Pydantic Modules ---")
        for mod in result.system_design.modules:
            print(f"- {mod.name}: owns entities={mod.owns_entities}, workflows={mod.owns_workflows}")
            
        print("\n--- NetworkX Dependency Graph Nodes ---")
        for node in result.dependency_graph['nodes']:
            print(f"- {node['id']} (Type: {node['type']})")
            
        print("\n--- NetworkX Dependency Graph Edges ---")
        for edge in result.dependency_graph['links']:
            print(f"- {edge['source']} --[{edge['relation']}]--> {edge['target']}")
    else:
        print("\n❌ System Design Failed.")
        print(json.dumps(result.validation_errors, indent=2))

if __name__ == "__main__":
    run()
