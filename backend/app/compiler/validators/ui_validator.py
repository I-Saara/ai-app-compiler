from ...schemas.ui import UISchema
from ...schemas.api import APISchema

def validate_ui(ui_schema: UISchema, api_schema: APISchema) -> UISchema:
    errors = []
    
    # Precompute API endpoints and their required request fields
    api_ops = {}
    for ep in api_schema.endpoints:
        api_ops[ep.operation_id] = {f.name for f in ep.request_schema if f.required}

    component_ids = set()

    for comp in ui_schema.components:
        if comp.id in component_ids:
            errors.append(f"Duplicate component ID: {comp.id}")
        component_ids.add(comp.id)

        # API Binding Validation
        if comp.binds_to_api:
            if comp.binds_to_api not in api_ops:
                errors.append(f"Component '{comp.id}' binds to non-existent API operation: '{comp.binds_to_api}'")
            else:
                # If it's a form, verify it has inputs for all required API request fields
                if comp.type == "Form":
                    form_fields = {f.name for f in comp.fields}
                    required_api_fields = api_ops[comp.binds_to_api]
                    missing_fields = required_api_fields - form_fields
                    if missing_fields:
                        errors.append(f"Form '{comp.id}' is missing required API fields: {missing_fields}")

    # Page Validation
    seen_routes = set()
    for page in ui_schema.pages:
        if page.route in seen_routes:
            errors.append(f"Duplicate page route: {page.route}")
        seen_routes.add(page.route)
        
        for c_id in page.components:
            if c_id not in component_ids:
                errors.append(f"Page '{page.route}' renders non-existent component: '{c_id}'")

    if errors:
        raise ValueError(f"UI Validation Failed: {errors}")
        
    return ui_schema
