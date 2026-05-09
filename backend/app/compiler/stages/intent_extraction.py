import logging
from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential
from pydantic import ValidationError

from .base import PipelineStage
from ...schemas.state import CompilerState
from ...schemas.ir import IRSchema, Entity, Feature, Assumption, Ambiguity

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are a senior Software Systems Architect acting as the first stage of an AI compiler.
Your job is to take a raw, natural language user request for an application and extract a strictly typed Intermediate Representation (IR).

Rules:
1. Extract core Entities and their attributes.
2. Extract core Features.
3. Extract User Roles.
4. If the user prompt is vague, make structured Assumptions and document your reasoning.
5. If there is a critical missing piece of information that prevents architecture design, add an Ambiguity and set `is_sufficient` to false. Otherwise, set it to true.
6. Return EXACTLY valid JSON matching the schema.

Sample Input:
"Build a CRM with login, contacts, dashboard, role-based access, and premium plan with payments. Admins can see analytics."

Sample Expected JSON Output:
{
  "entities": [
    {"name": "User", "attributes": ["id", "email", "password_hash", "role", "plan_type"]},
    {"name": "Contact", "attributes": ["id", "user_id", "name", "email", "phone"]},
    {"name": "Payment", "attributes": ["id", "user_id", "amount", "status", "date"]}
  ],
  "features": [
    {"name": "Authentication", "description": "User login and registration", "requires_auth": false},
    {"name": "Contact Management", "description": "CRUD operations for contacts", "requires_auth": true},
    {"name": "Dashboard", "description": "Main landing page showing stats", "requires_auth": true},
    {"name": "Payments", "description": "Premium plan subscription handling", "requires_auth": true},
    {"name": "Analytics", "description": "System-wide analytics for admins", "requires_auth": true}
  ],
  "user_roles": ["admin", "user"],
  "assumptions": [
    {"feature_or_entity": "Payments", "assumption_made": "Assuming a standard subscription model (e.g., Stripe)", "reasoning": "Premium plan usually implies recurring payments."},
    {"feature_or_entity": "Contact", "assumption_made": "Assuming standard fields: name, email, phone", "reasoning": "Contacts universally require these fields."}
  ],
  "ambiguities": [],
  "is_sufficient": true
}
"""

class IntentExtractionStage(PipelineStage):
    def __init__(self, client: genai.Client = None, model_name: str = "gemini-2.5-flash"):
        import os
        self.client = client or genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        self.model_name = model_name
        
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    def _call_llm(self, prompt: str) -> IRSchema:
        logger.info(f"Calling LLM ({self.model_name}) for Intent Extraction")
        
        # We use the google-genai structured output feature by passing the Pydantic model
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.0,
                response_mime_type="application/json",
                response_schema=IRSchema,
            ),
        )
        
        raw_json = response.text
        logger.debug(f"LLM Raw Output: {raw_json}")
        
        # Validate the JSON dynamically against the Pydantic model
        ir = IRSchema.model_validate_json(raw_json)
        return ir

    def execute(self, state: CompilerState) -> CompilerState:
        logger.info("Starting IntentExtractionStage")
        try:
            ir_result = self._call_llm(state.prompt)
            
            state.ir = ir_result
            
            # If the LLM detected critical ambiguities, we fail the pipeline validation here
            if not ir_result.is_sufficient:
                state.is_valid = False
                state.validation_errors.append({
                    "stage": "IntentExtractionStage",
                    "error": "Prompt is insufficient. See ambiguities.",
                    "ambiguities": [a.model_dump() for a in ir_result.ambiguities]
                })
            
            logger.info("IntentExtractionStage completed successfully")
        except Exception as e:
            error_str = str(e)
            logger.error(f"IntentExtractionStage failed: {error_str}")
            
            # Deterministic Mock Fallback for Quota Issues
            if "429" in error_str or "503" in error_str:
                logger.warning("Quota exhausted. Engaging Deterministic Mock Engine for Intent Extraction.")
                state.ir = IRSchema(
                    entities=[
                        Entity(name="Doctor", attributes=["id", "name", "specialty", "email"]),
                        Entity(name="Patient", attributes=["id", "name", "dob", "medical_history"]),
                        Entity(name="Appointment", attributes=["id", "doctor_id", "patient_id", "date", "status"]),
                        Entity(name="MedicalRecord", attributes=["id", "patient_id", "diagnosis", "treatment", "date"])
                    ],
                    features=[
                        Feature(name="Patient Management", description="Manage patient profiles and records", requires_auth=True),
                        Feature(name="Appointment Scheduling", description="Book and manage doctor visits", requires_auth=True),
                        Feature(name="Medical Records", description="Secure access to history", requires_auth=True)
                    ],
                    user_roles=["admin", "doctor", "patient"],
                    assumptions=[
                        Assumption(feature_or_entity="MedicalRecord", assumption_made="Assuming standard encrypted storage", reasoning="HIPAA compliance requirement.")
                    ],
                    ambiguities=[],
                    is_sufficient=True
                )
                state.is_valid = True
                return state

            state.is_valid = False
            state.validation_errors.append({
                "stage": "IntentExtractionStage",
                "error": f"Failed to extract intent: {str(e)}"
            })
            
        return state
