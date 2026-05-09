import re
import hashlib
import json
from ...schemas.db import DBSchema

def to_snake_case(name: str) -> str:
    """Converts CamelCase or mixed case to strictly normalized snake_case."""
    # Special handling for ID
    name = re.sub(r'ID$', 'Id', name)
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower().replace('__', '_')

def normalize_and_validate_db(schema: DBSchema) -> DBSchema:
    table_names = {t.name for t in schema.tables}
    errors = []

    for table in schema.tables:
        col_names = set()
        for col in table.columns:
            # Enforce naming normalization
            col.name = to_snake_case(col.name)
            
            if col.name in col_names:
                errors.append(f"Duplicate column {col.name} in table {table.name}")
            col_names.add(col.name)
            
            # Foreign Key Resolution
            if col.foreign_key:
                try:
                    ref_table, ref_col = col.foreign_key.split('.')
                    if ref_table not in table_names:
                        errors.append(f"Invalid foreign key '{col.foreign_key}' in '{table.name}'. Table '{ref_table}' not found.")
                except ValueError:
                    errors.append(f"Invalid foreign key format '{col.foreign_key}' in '{table.name}'. Expected <table_name>.<column_name>")
                    
        # Relationship mapping
        for rel in table.relationships:
            if rel.target_table not in table_names:
                errors.append(f"Invalid relationship target '{rel.target_table}' in '{table.name}'")
                
            # Junction Table Enforcement for N:M
            if rel.type == "many_to_many":
                # A junction table usually combines the two table names
                junction_candidates = [
                    f"{table.name}{rel.target_table}",
                    f"{rel.target_table}{table.name}",
                    f"{table.name}_{rel.target_table}",
                    f"{rel.target_table}_{table.name}"
                ]
                
                # We expect the LLM to have generated a junction table with these two FKs
                found_junction = False
                for j_table in schema.tables:
                    if j_table.name in junction_candidates or j_table.name.replace('_', '').lower() in [jc.lower() for jc in junction_candidates]:
                        found_junction = True
                        break
                
                if not found_junction:
                    errors.append(f"M:N relationship between {table.name} and {rel.target_table} is missing a junction table.")

    if errors:
        raise ValueError(f"Database Schema Validation Failed: {errors}")
        
    # Generate schema hash for versioning/metadata
    # Serialize the tables deterministically to hash them
    dump = json.dumps([t.model_dump() for t in schema.tables], sort_keys=True)
    schema_hash = hashlib.sha256(dump.encode()).hexdigest()
    schema.metadata = type("DBMetadata", (), {"schema_hash": schema_hash})() # Mocking the BaseModel instantiation

    return schema
