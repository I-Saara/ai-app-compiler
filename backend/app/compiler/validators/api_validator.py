import re
from ...schemas.api import APISchema
from ...schemas.db import DBSchema
from ...schemas.architecture import SystemArchitecture

def to_snake_case(name: str) -> str:
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower().replace('__', '_')

def normalize_and_validate_api(api_schema: APISchema, db_schema: DBSchema, arch: SystemArchitecture) -> APISchema:
    errors = []
    seen_routes = set()
    
    # Precompute DB tables and columns
    db_tables = {t.name: {c.name: c.type for c in t.columns} for t in db_schema.tables}
    
    # Precompute roles
    arch_roles = {p.role for p in arch.permissions}

    for endpoint in api_schema.endpoints:
        endpoint.operation_id = to_snake_case(endpoint.operation_id)
        
        # Route Uniqueness Validation
        route_key = f"{endpoint.method} {endpoint.path}"
        if route_key in seen_routes:
            errors.append(f"Duplicate route detected: {route_key}")
        seen_routes.add(route_key)
        
        # Auth Role Resolution
        if endpoint.required_role and endpoint.required_role not in arch_roles:
            errors.append(f"Invalid required_role '{endpoint.required_role}' in '{endpoint.operation_id}'. Must be one of {arch_roles}")
            
        # DB Table Consistency
        if endpoint.depends_on_table not in db_tables:
            errors.append(f"Endpoint '{endpoint.operation_id}' depends on non-existent table '{endpoint.depends_on_table}'")
            continue
            
        valid_columns = db_tables[endpoint.depends_on_table]
        
        # Endpoint-field <-> DB-field consistency
        for req_field in endpoint.request_schema:
            req_field.name = to_snake_case(req_field.name)
            if req_field.name not in valid_columns:
                errors.append(f"Request field '{req_field.name}' in '{endpoint.operation_id}' does not exist in table '{endpoint.depends_on_table}'")
                
        for res_field in endpoint.response_schema:
            res_field.name = to_snake_case(res_field.name)
            if res_field.name not in valid_columns and res_field.name != "id":
                errors.append(f"Response field '{res_field.name}' in '{endpoint.operation_id}' does not exist in table '{endpoint.depends_on_table}'")
                
    if errors:
        raise ValueError(f"API Validation Failed: {errors}")
        
    return api_schema
