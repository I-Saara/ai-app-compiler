from typing import Dict, List
import hashlib
from ...schemas.db import DBSchema, DBTable, DBColumn
from ...schemas.api import APISchema, APIEndpoint, APIField
from ...schemas.export import FileNode

class BackendExporter:
    def export(self, db_schema: DBSchema, api_schema: APISchema) -> List[FileNode]:
        files = []
        
        # 1. Generate models.py (SQLAlchemy)
        models_content = self._generate_models(db_schema)
        files.append(self._create_node("backend/app/models.py", models_content))
        
        # 2. Generate schemas.py (Pydantic)
        schemas_content = self._generate_schemas(api_schema)
        files.append(self._create_node("backend/app/schemas.py", schemas_content))
        
        # 3. Generate api.py (FastAPI Routes)
        api_content = self._generate_api(api_schema)
        files.append(self._create_node("backend/app/api.py", api_content))
        
        # 4. Generate main.py (FastAPI App)
        main_content = self._generate_main()
        files.append(self._create_node("backend/main.py", main_content))
        
        # 5. Generate requirements.txt
        req_content = "fastapi\nuvicorn\nsqlalchemy\npydantic\n"
        files.append(self._create_node("backend/requirements.txt", req_content))
        
        return files

    def _create_node(self, path: str, content: str) -> FileNode:
        content_hash = hashlib.sha256(content.encode('utf-8')).hexdigest()
        return FileNode(path=path, content=content, hash=content_hash, generated_by="BackendExporter")

    def _generate_models(self, db_schema: DBSchema) -> str:
        lines = [
            "from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey",
            "from sqlalchemy.orm import declarative_base",
            "",
            "Base = declarative_base()",
            ""
        ]
        
        type_mapping = {
            "String": "String", "Integer": "Integer", "Float": "Float", 
            "Boolean": "Boolean", "DateTime": "DateTime"
        }
        
        for table in db_schema.tables:
            lines.append(f"class {table.name}(Base):")
            lines.append(f"    __tablename__ = '{table.name.lower()}'")
            
            for col in table.columns:
                args = [type_mapping[col.type]]
                if col.foreign_key:
                    args.append(f"ForeignKey('{col.foreign_key.lower()}')")
                if col.primary_key:
                    args.append("primary_key=True")
                if col.index:
                    args.append("index=True")
                if col.unique:
                    args.append("unique=True")
                if col.nullable:
                    args.append("nullable=True")
                else:
                    args.append("nullable=False")
                    
                lines.append(f"    {col.name} = Column({', '.join(args)})")
            lines.append("")
            
        return "\n".join(lines)

    def _generate_schemas(self, api_schema: APISchema) -> str:
        lines = [
            "from pydantic import BaseModel",
            "from typing import Optional, List",
            ""
        ]
        
        type_mapping = {
            "String": "str", "Integer": "int", "Float": "float", 
            "Boolean": "bool", "DateTime": "str"
        }
        
        for ep in api_schema.endpoints:
            # Request Schema
            if ep.request_schema:
                req_name = "".join(x.capitalize() for x in ep.operation_id.split('_')) + "Request"
                lines.append(f"class {req_name}(BaseModel):")
                for field in ep.request_schema:
                    py_type = type_mapping[field.type]
                    type_str = py_type if field.required else f"Optional[{py_type}] = None"
                    lines.append(f"    {field.name}: {type_str}")
                lines.append("")
                
            # Response Schema
            if ep.response_schema:
                res_name = "".join(x.capitalize() for x in ep.operation_id.split('_')) + "Response"
                lines.append(f"class {res_name}(BaseModel):")
                for field in ep.response_schema:
                    py_type = type_mapping[field.type]
                    type_str = py_type if field.required else f"Optional[{py_type}] = None"
                    lines.append(f"    {field.name}: {type_str}")
                lines.append("")
                
        return "\n".join(lines)

    def _generate_api(self, api_schema: APISchema) -> str:
        lines = [
            "from fastapi import APIRouter, Depends, HTTPException",
            "from . import schemas, models",
            "",
            "router = APIRouter()",
            ""
        ]
        
        for ep in api_schema.endpoints:
            req_name = "".join(x.capitalize() for x in ep.operation_id.split('_')) + "Request" if ep.request_schema else None
            res_name = "".join(x.capitalize() for x in ep.operation_id.split('_')) + "Response" if ep.response_schema else None
            
            res_type = f"response_model=schemas.{res_name}" if res_name else ""
            route_dec = f"@router.{ep.method.lower()}('{ep.path}', {res_type})"
            
            lines.append(route_dec)
            
            args = []
            if req_name:
                args.append(f"payload: schemas.{req_name}")
            
            lines.append(f"def {ep.operation_id}({', '.join(args)}):")
            lines.append(f"    # TODO: Implement {ep.crud_operation} logic for {ep.depends_on_table}")
            lines.append(f"    pass")
            lines.append("")
            
        return "\n".join(lines)

    def _generate_main(self) -> str:
        return (
            "from fastapi import FastAPI\n"
            "from app.api import router\n"
            "\n"
            "app = FastAPI(title='Generated API')\n"
            "app.include_router(router)\n"
            "\n"
            "@app.get('/health')\n"
            "def health_check():\n"
            "    return {'status': 'ok'}\n"
        )
