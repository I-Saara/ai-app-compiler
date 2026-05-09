from fastapi import FastAPI, APIRouter
from pydantic import create_model
from typing import Optional
import inspect
import re
from ...schemas.api import APISchema

def get_python_type(type_str: str):
    mapping = {
        "String": str,
        "Integer": int,
        "Float": float,
        "Boolean": bool,
        "DateTime": str
    }
    return mapping.get(type_str, str)

class DynamicFastAPIBuilder:
    """
    Dynamically compiles the declarative APISchema into a live FastAPI application,
    primarily to automatically generate and validate the final OpenAPI specification.
    """
    def __init__(self, schema: APISchema):
        self.schema = schema
        self.app = FastAPI(title="Compiler Generated API", version=schema.metadata.version)
        self.router = APIRouter()

    def build(self) -> FastAPI:
        for ep in self.schema.endpoints:
            req_fields = {}
            for field in ep.request_schema:
                py_type = get_python_type(field.type)
                req_fields[field.name] = (py_type, ... if field.required else None)
                
            RequestModel = create_model(f"{ep.operation_id.title()}Request", **req_fields) if req_fields else None

            res_fields = {}
            for field in ep.response_schema:
                py_type = get_python_type(field.type)
                res_fields[field.name] = (py_type, ... if field.required else None)
                
            ResponseModel = create_model(f"{ep.operation_id.title()}Response", **res_fields) if res_fields else None

            async def dummy_endpoint():
                return {}
            
            # Hack to rewrite the function signature so FastAPI's OpenAPI generator registers the body/path parameters correctly
            sig_params = []
            if RequestModel and ep.method in ["POST", "PUT", "PATCH"]:
                sig_params.append(inspect.Parameter("body", inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=RequestModel))
            
            path_params = re.findall(r'{(.*?)}', ep.path)
            for pp in path_params:
                sig_params.append(inspect.Parameter(pp, inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=str))
                
            for qp in ep.query_parameters:
                annotation = Optional[get_python_type(qp.type)] if not qp.required else get_python_type(qp.type)
                default = None if not qp.required else inspect.Parameter.empty
                sig_params.append(inspect.Parameter(qp.name, inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=annotation, default=default))

            dummy_endpoint.__signature__ = inspect.Signature(sig_params)
            
            self.router.add_api_route(
                path=ep.path,
                endpoint=dummy_endpoint,
                methods=[ep.method],
                operation_id=ep.operation_id,
                response_model=ResponseModel,
            )
            
        self.app.include_router(self.router)
        return self.app
