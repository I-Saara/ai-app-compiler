import os
import logging
import json
import sys

# Add the project root to the python path so we can import from app
sys.path.append(os.path.dirname(__file__))

from app.compiler.stages.intent_extraction import IntentExtractionStage
from app.schemas.state import CompilerState

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

if not os.environ.get("GEMINI_API_KEY"):
    print("❌ ERROR: GEMINI_API_KEY environment variable is not set. The LLM client cannot be initialized.")
    print("Please run: export GEMINI_API_KEY='your_api_key' before running this script.")
    sys.exit(1)

# 1. A clear prompt
prompt_1 = "Build a CRM with login, contacts, dashboard, role-based access, and premium plan with payments. Admins can see analytics."

# 2. A vague prompt
prompt_2 = "Build a social network."

def run_extraction(prompt):
    print(f"\n{'='*50}\nTesting Prompt: '{prompt}'\n{'='*50}")
    stage = IntentExtractionStage()
    state = CompilerState(prompt=prompt)

    result = stage.execute(state)

    if result.is_valid and result.ir:
        print("\n✅ Extraction Success! IR Output:")
        print(result.ir.model_dump_json(indent=2))
    else:
        print("\n❌ Extraction Failed or Ambiguous.")
        if result.ir:
            print(result.ir.model_dump_json(indent=2))
        print("\nValidation Errors:")
        print(json.dumps(result.validation_errors, indent=2))

if __name__ == "__main__":
    run_extraction(prompt_1)
    run_extraction(prompt_2)
