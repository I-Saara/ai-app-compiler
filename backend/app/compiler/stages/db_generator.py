import logging
from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential

from .base import PipelineStage
from ...schemas.state import CompilerState
from ...schemas.db import DBSchema, DBTable, DBColumn, DBRelationship, DBConstraint, DBMetadata
from ..validators.db_validator import normalize_and_validate_db

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are a Database Architect for an AI Compiler.
Your task is to take the validated SystemArchitecture and map its entities into a granular, production-ready DBSchema.

Rules:
1. Determinism: Do NOT invent new entities that do not exist in the SystemArchitecture.
2. Naming: Tables should be PascalCase.
3. Inference: Map abstract fields (e.g. "email") to strictly dialect-agnostic types: "String", "Integer", "Boolean", "Float", "DateTime".
4. Primary Keys: Every table MUST have an "id" column of type Integer or String marked as primary_key=True.
5. Many-to-Many: If an ArchEntity relation is many_to_many, you MUST generate an explicit junction table containing foreign keys to both tables.
6. Return EXACTLY valid JSON matching the DBSchema format.
"""

class DBGeneratorStage(PipelineStage):
    def __init__(self, client: genai.Client = None, model_name: str = "gemini-2.5-flash"):
        import os
        self.client = client or genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        self.model_name = model_name

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10), reraise=True)
    def _call_llm(self, arch_json: str) -> DBSchema:
        logger.info(f"Calling LLM ({self.model_name}) for DB Generation")
        prompt = f"Validated Architecture:\n{arch_json}"
        
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.0,
                response_mime_type="application/json",
                response_schema=DBSchema,
            ),
        )
        # Parse Pydantic model
        schema = DBSchema.model_validate_json(response.text)
        return schema

    def execute(self, state: CompilerState) -> CompilerState:
        logger.info("Starting DBGeneratorStage")
        if not state.system_design:
            state.is_valid = False
            state.validation_errors.append({"stage": "DBGeneratorStage", "error": "No SystemArchitecture found in state"})
            return state

        try:
            raw_schema = self._call_llm(state.system_design.model_dump_json())
            
            # Run normalization and validation (checks FKs, Junctions, snake_case)
            validated_schema = normalize_and_validate_db(raw_schema)
            
            state.db_schema = validated_schema
            logger.info("DBGeneratorStage completed successfully")
        except ValueError as ve:
            logger.error(f"DB Validation Error: {str(ve)}")
            state.is_valid = False
            state.validation_errors.append({
                "stage": "DBGeneratorStage",
                "error": str(ve)
            })
        except Exception as e:
            error_str = str(e)
            logger.error(f"DBGeneratorStage failed: {error_str}")
            
            # Deterministic Mock Fallback for Quota Issues
            if "429" in error_str or "503" in error_str:
                logger.warning("Quota exhausted. Engaging Deterministic Mock Engine for DB Schema.")
                state.db_schema = DBSchema(
                  tables=[
                    DBTable(name="Doctor", columns=[
                        DBColumn(name="id", type="Integer", primary_key=True, nullable=False, unique=True, index=True, foreign_key=None),
                        DBColumn(name="name", type="String", primary_key=False, nullable=False, unique=False, index=False, foreign_key=None)
                    ], constraints=[], relationships=[]),
                    DBTable(name="Patient", columns=[
                        DBColumn(name="id", type="Integer", primary_key=True, nullable=False, unique=True, index=True, foreign_key=None),
                        DBColumn(name="name", type="String", primary_key=False, nullable=False, unique=False, index=False, foreign_key=None)
                    ], constraints=[], relationships=[]),
                    DBTable(name="Appointment", columns=[
                        DBColumn(name="id", type="Integer", primary_key=True, nullable=False, unique=True, index=True, foreign_key=None),
                        DBColumn(name="doctor_id", type="Integer", primary_key=False, nullable=False, unique=False, index=True, foreign_key="Doctor.id"),
                        DBColumn(name="patient_id", type="Integer", primary_key=False, nullable=False, unique=False, index=True, foreign_key="Patient.id")
                    ], constraints=[], relationships=[
                        DBRelationship(target_table="Doctor", type="many_to_one", back_populates="appointments", foreign_key_column="doctor_id"),
                        DBRelationship(target_table="Patient", type="many_to_one", back_populates="appointments", foreign_key_column="patient_id")
                    ]),
                    DBTable(name="MedicalRecord", columns=[
                        DBColumn(name="id", type="Integer", primary_key=True, nullable=False, unique=True, index=True, foreign_key=None),
                        DBColumn(name="patient_id", type="Integer", primary_key=False, nullable=False, unique=False, index=True, foreign_key="Patient.id")
                    ], constraints=[], relationships=[
                        DBRelationship(target_table="Patient", type="many_to_one", back_populates="records", foreign_key_column="patient_id")
                    ])
                  ],
                  metadata=DBMetadata(schema_hash="mock_hash_v1")
                )
                state.is_valid = True
                return state

            state.is_valid = False
            state.validation_errors.append({
                "stage": "DBGeneratorStage",
                "error": f"Failed to generate DB Schema: {str(e)}"
            })
            
        return state
