from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, ForeignKey, Table, UniqueConstraint
from sqlalchemy.orm import declarative_base, relationship
from ...schemas.db import DBSchema, DBTable

def get_sa_type(type_str: str):
    mapping = {
        "String": String,
        "Integer": Integer,
        "Boolean": Boolean,
        "DateTime": DateTime,
        "Float": Float
    }
    return mapping.get(type_str, String)

class DynamicModelBuilder:
    """
    Dynamically compiles the declarative Pydantic DBSchema into an executable SQLAlchemy DeclarativeBase model.
    """
    def __init__(self, schema: DBSchema):
        self.schema = schema
        self.Base = declarative_base()
        self.models = {}

    def build(self):
        # Pass 1: Build the model classes and their columns
        for table_def in self.schema.tables:
            attrs = {
                '__tablename__': table_def.name.lower(),
            }
            
            for col in table_def.columns:
                col_args = [get_sa_type(col.type)]
                if col.foreign_key:
                    ref_table, ref_col = col.foreign_key.split('.')
                    col_args.append(ForeignKey(f"{ref_table.lower()}.{ref_col}"))
                    
                attrs[col.name] = Column(
                    *col_args,
                    primary_key=col.primary_key,
                    nullable=col.nullable,
                    unique=col.unique,
                    index=col.index
                )
            
            # Construct constraints
            if table_def.constraints:
                table_args = []
                for const in table_def.constraints:
                    if const.type == "unique":
                        table_args.append(UniqueConstraint(*const.fields, name=const.name))
                if table_args:
                    attrs['__table_args__'] = tuple(table_args)
            
            # Dynamically create the Python class
            model_class = type(table_def.name, (self.Base,), attrs)
            self.models[table_def.name] = model_class
            
        # Pass 2: Attach ORM relationships
        for table_def in self.schema.tables:
            model_class = self.models[table_def.name]
            for rel in table_def.relationships:
                # Basic representation. For full production M:N, we would define the secondary Table object here.
                target_model_name = rel.target_table
                if target_model_name in self.models:
                    setattr(model_class, target_model_name.lower() + "_rel", 
                            relationship(self.models[target_model_name].__name__, back_populates=rel.back_populates))

        return self.Base, self.models
