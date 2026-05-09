from pydantic import BaseModel, Field
from typing import Optional

class RepairTrace(BaseModel):
    stage_name: str = Field(..., description="The name of the compiler stage that failed")
    error_message: str = Field(..., description="The validation error message that triggered the repair")
    repair_prompt: str = Field(..., description="The highly localized prompt sent to the LLM to fix the error")
    succeeded: bool = Field(..., description="Whether the repair attempt successfully passed validation")
    attempt_number: int = Field(..., description="The retry attempt number (1-3)")
