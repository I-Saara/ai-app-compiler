import os
import sys
import logging

sys.path.append(os.path.dirname(__file__))

from app.compiler.engine.export_engine import ExportEngine
from app.schemas.export import ExportConfig
from app.schemas.state import CompilerState
from app.schemas.db import DBSchema, DBTable, DBColumn
from app.schemas.api import APISchema, APIEndpoint, APIField, APIMetadata
from app.schemas.ui import UISchema, UIPage, UIComponent, UIField, UIMetadata

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def run():
    print("="*50)
    print("Running Live Exporter Simulation...")
    print("="*50)
    
    # 1. Create robust dummy models that would pass the compiler
    db = DBSchema(
        tables=[
            DBTable(name="User", columns=[
                DBColumn(name="id", type="Integer", primary_key=True, nullable=False, unique=False, index=False, foreign_key=None),
                DBColumn(name="email", type="String", primary_key=False, nullable=False, unique=True, index=False, foreign_key=None)
            ], constraints=[], relationships=[])
        ],
        metadata=None
    )
    
    api = APISchema(
        endpoints=[
            APIEndpoint(
                operation_id="create_user", method="POST", path="/users", crud_operation="create", depends_on_table="User", required_role=None,
                query_parameters=[],
                request_schema=[APIField(name="email", type="String", required=True)],
                response_schema=[APIField(name="id", type="Integer", required=True)]
            )
        ],
        metadata=APIMetadata(version="1.0")
    )
    
    ui = UISchema(
        components=[
            UIComponent(id="RegistrationForm", type="Form", binds_to_api="create_user", fields=[
                UIField(name="email", label="Email Address", input_type="email", required=True)
            ])
        ],
        pages=[
            UIPage(route="/signup", title="Create Account", requires_auth=False, components=["RegistrationForm"])
        ],
        metadata=UIMetadata(theme="light")
    )
    
    state = CompilerState(prompt="n/a", db_schema=db, api_schema=api, ui_schema=ui)
    
    # 2. Configure Exporter to write to output/sample_app
    output_dir = os.path.join(os.path.dirname(__file__), "output", "sample_app")
    config = ExportConfig(output_dir=output_dir, dry_run=False, force_overwrite=True)
    engine = ExportEngine(config=config)
    
    # 3. Export
    state = engine.export(state)
    
    if state.is_valid and state.export_manifest:
        print(f"\n✅ Successfully exported {len(state.export_manifest.files)} files to {output_dir}!")
        print("\n--- Generated Files ---")
        for path in state.export_manifest.files.keys():
            print(f"  📁 {path}")
    else:
        print("\n❌ Export Failed.")
        print(state.validation_errors)

if __name__ == "__main__":
    run()
