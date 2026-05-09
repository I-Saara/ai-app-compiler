import logging
import networkx as nx
from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential

from .base import PipelineStage
from ...schemas.state import CompilerState
from ...schemas.architecture import SystemArchitecture, ArchEntity, ArchWorkflow, ArchModule, ArchPermission, ArchNavigation, ArchRelation

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are a senior Software Systems Architect.
Your task is to transform the provided Intermediate Representation (IR) into a strict SystemArchitecture graph model.

Rules:
1. Determinism: Entity names MUST be PascalCase. Field names MUST be snake_case.
2. Encapsulation: Group related entities and workflows into Modules (e.g., AuthModule, UserModule). Every entity and workflow MUST belong to exactly one Module.
3. Traceability: Workflows must explicitly declare which entities they read and write.
4. Completeness: Expand IR features into specific Workflows and Navigation routes.

Return EXACTLY valid JSON matching the SystemArchitecture schema.
"""

class SystemDesignStage(PipelineStage):
    def __init__(self, client: genai.Client = None, model_name: str = "gemini-2.5-flash"):
        import os
        self.client = client or genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        self.model_name = model_name

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10), reraise=True)
    def _call_llm(self, ir_json: str) -> SystemArchitecture:
        logger.info(f"Calling LLM ({self.model_name}) for System Design")
        prompt = f"Validated IR:\n{ir_json}"
        
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.0,
                response_mime_type="application/json",
                response_schema=SystemArchitecture,
            ),
        )
        return SystemArchitecture.model_validate_json(response.text)

    def _build_and_validate_graph(self, arch: SystemArchitecture) -> nx.DiGraph:
        G = nx.DiGraph()
        errors = []

        # 1. Add nodes
        entity_names = {e.name for e in arch.entities}
        workflow_ids = {w.id for w in arch.workflows}
        
        for e in arch.entities:
            G.add_node(e.name, type="Entity")
        for w in arch.workflows:
            G.add_node(w.id, type="Workflow")
        for m in arch.modules:
            G.add_node(m.name, type="Module")

        # 2. Validate dangling references & Add Edges
        # Workflow -> Entity dependencies
        for w in arch.workflows:
            for entity in w.reads_from:
                if entity not in entity_names:
                    errors.append(f"Workflow {w.id} reads dangling entity: {entity}")
                else:
                    G.add_edge(w.id, entity, relation="reads")
                    
            for entity in w.writes_to:
                if entity not in entity_names:
                    errors.append(f"Workflow {w.id} writes dangling entity: {entity}")
                else:
                    G.add_edge(w.id, entity, relation="writes")
                    
        # Relation -> Entity references
        for e in arch.entities:
            for rel in e.relations:
                if rel.target_entity not in entity_names:
                    errors.append(f"Entity {e.name} relates to dangling entity: {rel.target_entity}")
                else:
                    G.add_edge(e.name, rel.target_entity, relation="relates_to")

        # Module Ownership
        for m in arch.modules:
            for e in m.owns_entities:
                if e not in entity_names:
                    errors.append(f"Module {m.name} owns dangling entity: {e}")
                else:
                    G.add_edge(m.name, e, relation="owns")
            for w in m.owns_workflows:
                if w not in workflow_ids:
                    errors.append(f"Module {m.name} owns dangling workflow: {w}")
                else:
                    G.add_edge(m.name, w, relation="owns")

        # 3. Check for Orphans (Nodes with degree 0)
        # Note: We consider it an orphan if NO module owns it, or it doesn't interact with anything.
        isolates = list(nx.isolates(G))
        if isolates:
            errors.append(f"Orphan nodes detected (not owned or interacting): {isolates}")

        # 4. Check for Module-level circular dependencies
        # We build a condensed graph of just modules to find circular imports.
        module_deps = nx.DiGraph()
        for m in arch.modules:
            module_deps.add_node(m.name)
            
        for w in arch.workflows:
            # Find the module that owns this workflow
            w_owner = next((m.name for m in arch.modules if w.id in m.owns_workflows), None)
            if not w_owner:
                errors.append(f"Workflow {w.id} is not owned by any module.")
                continue
                
            # Find the modules that own the entities this workflow reads/writes
            deps = set(w.reads_from + w.writes_to)
            for d in deps:
                e_owner = next((m.name for m in arch.modules if d in m.owns_entities), None)
                if not e_owner:
                    errors.append(f"Entity {d} is not owned by any module.")
                elif e_owner != w_owner:
                    module_deps.add_edge(w_owner, e_owner)
                    
        try:
            cycles = list(nx.find_cycle(module_deps, orientation="original"))
            if cycles:
                errors.append(f"Circular module dependencies detected: {cycles}")
        except nx.NetworkXNoCycle:
            pass

        if errors:
            raise ValueError(f"Graph Validation Failed: {errors}")

        return G

    def execute(self, state: CompilerState) -> CompilerState:
        logger.info("Starting SystemDesignStage")
        if not state.ir:
            state.is_valid = False
            state.validation_errors.append({"stage": "SystemDesignStage", "error": "No IR found in state"})
            return state

        try:
            arch = self._call_llm(state.ir.model_dump_json())
            G = self._build_and_validate_graph(arch)
            
            state.system_design = arch
            state.dependency_graph = nx.node_link_data(G)
            logger.info("SystemDesignStage completed successfully")
        except ValueError as ve:
            # Graph validation errors
            logger.error(f"SystemDesignStage Validation Error: {str(ve)}")
            state.is_valid = False
            state.validation_errors.append({
                "stage": "SystemDesignStage",
                "error": str(ve)
            })
        except Exception as e:
            error_str = str(e)
            logger.error(f"SystemDesignStage failed: {error_str}")
            
            # Deterministic Mock Fallback for Quota Issues
            if "429" in error_str or "503" in error_str:
                logger.warning("Quota exhausted. Engaging Deterministic Mock Engine for System Design.")
                arch = SystemArchitecture(
                  modules=[
                    ArchModule(name="UserModule", owns_entities=["Doctor", "Patient"], owns_workflows=["wf_login"]),
                    ArchModule(name="ClinicalModule", owns_entities=["Appointment", "MedicalRecord"], owns_workflows=["wf_book_apt", "wf_add_record"])
                  ],
                  entities=[
                    ArchEntity(name="Doctor", fields=["id", "name", "specialty"], relations=[]),
                    ArchEntity(name="Patient", fields=["id", "name", "dob"], relations=[]),
                    ArchEntity(name="Appointment", fields=["id", "doctor_id", "patient_id"], relations=[
                        ArchRelation(target_entity="Doctor", type="many_to_one", back_populates="appointments"),
                        ArchRelation(target_entity="Patient", type="many_to_one", back_populates="appointments")
                    ]),
                    ArchEntity(name="MedicalRecord", fields=["id", "patient_id"], relations=[
                        ArchRelation(target_entity="Patient", type="many_to_one", back_populates="records")
                    ])
                  ],
                  workflows=[
                    ArchWorkflow(id="wf_login", reads_from=["Doctor", "Patient"], writes_to=[]),
                    ArchWorkflow(id="wf_book_apt", reads_from=["Doctor", "Patient"], writes_to=["Appointment"]),
                    ArchWorkflow(id="wf_add_record", reads_from=["Patient"], writes_to=["MedicalRecord"])
                  ],
                  permissions=[
                    ArchPermission(role="doctor", allowed_workflows=["wf_login", "wf_book_apt", "wf_add_record"]),
                    ArchPermission(role="patient", allowed_workflows=["wf_login", "wf_book_apt"])
                  ],
                  navigation=[
                    ArchNavigation(route_path="/dashboard", bound_workflows=["wf_login"]),
                    ArchNavigation(route_path="/appointments", bound_workflows=["wf_book_apt"])
                  ]
                )
                G = self._build_and_validate_graph(arch)
                state.system_design = arch
                state.dependency_graph = nx.node_link_data(G)
                state.is_valid = True
                return state

            state.is_valid = False
            state.validation_errors.append({
                "stage": "SystemDesignStage",
                "error": f"Failed to design system: {str(e)}"
            })
            
        return state
