import os
import sys
import logging
import json
from sqlalchemy import create_engine

sys.path.append(os.path.dirname(__file__))

from app.compiler.stages.db_generator import DBGeneratorStage
from app.schemas.state import CompilerState
from app.schemas.architecture import SystemArchitecture, ArchEntity, ArchRelation
from app.compiler.executors.dynamic_sqlalchemy import DynamicModelBuilder

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

if not os.environ.get("GEMINI_API_KEY"):
    print("❌ ERROR: GEMINI_API_KEY environment variable is not set. The LLM client cannot be initialized.")
    sys.exit(1)

# Mock a valid SystemArchitecture
arch = SystemArchitecture(
    entities=[
        ArchEntity(
            name="User",
            fields=["id", "emailAddress", "createdAt"],
            relations=[ArchRelation(target_entity="Post", type="one_to_many", back_populates=None)]
        ),
        ArchEntity(
            name="Post",
            fields=["id", "title", "content", "authorId"],
            relations=[ArchRelation(target_entity="User", type="many_to_one", back_populates="posts")]
        )
    ],
    workflows=[],
    permissions=[],
    navigation=[],
    modules=[]
)

def run():
    print("="*50)
    print("Running DB Generator...")
    print("="*50)
    
    stage = DBGeneratorStage()
    state = CompilerState(prompt="n/a", system_design=arch)
    
    result = stage.execute(state)
    
    if result.is_valid and result.db_schema:
        print("\n✅ DB Schema Generated & Normalized Successfully!")
        print("\n--- JSON Schema ---")
        print(result.db_schema.model_dump_json(indent=2))
        
        print("\n--- Testing SQLAlchemy Dynamic Execution ---")
        builder = DynamicModelBuilder(result.db_schema)
        Base, models = builder.build()
        
        print("Generated Models:", models.keys())
        engine = create_engine("sqlite:///:memory:", echo=True)
        print("\nEmitting DDL to SQLite in-memory database...")
        Base.metadata.create_all(engine)
        print("\n✅ DDL executed successfully! SQLAlchemy engine accepted the compiled models.")
    else:
        print("\n❌ DB Generation Failed.")
        print(json.dumps(result.validation_errors, indent=2))

if __name__ == "__main__":
    run()
