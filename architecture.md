# AI App Compiler Architecture

## 1. Project Objective
A production-grade "software compiler" pipeline that converts natural language app requests into executable full-stack application configurations using deterministic stages, typed contracts, validation passes, and targeted repair.

## 2. Folder Structure
```text
ai-app-compiler/
├── backend/
│   ├── app/
│   │   ├── core/               # Configuration, logging, pipeline state definition
│   │   ├── compiler/           # Core compiler engine
│   │   │   ├── pipeline.py     # Main execution flow coordinator
│   │   │   ├── state.py        # Compiler state management
│   │   │   ├── stages/         # Isolated generation stages
│   │   │   │   ├── __init__.py
│   │   │   │   ├── 01_intent_extraction.py
│   │   │   │   ├── 02_intermediate_rep.py
│   │   │   │   ├── 03_system_design.py
│   │   │   │   ├── 04_db_generator.py
│   │   │   │   ├── 05_api_generator.py
│   │   │   │   ├── 06_ui_generator.py
│   │   │   │   ├── 07_auth_generator.py
│   │   │   │   └── 08_dependency_linker.py
│   │   │   ├── validators/     # Validation engine
│   │   │   │   ├── __init__.py
│   │   │   │   ├── schema_validator.py
│   │   │   │   ├── cross_layer_validator.py
│   │   │   │   └── consistency_validator.py
│   │   │   ├── repair/         # Repair engine
│   │   │   │   ├── __init__.py
│   │   │   │   ├── repair_coordinator.py
│   │   │   │   └── component_repairers.py
│   │   │   └── executor/       # Execution awareness (runtime execution)
│   │   │       ├── __init__.py
│   │   │       ├── dynamic_runtime.py
│   │   │       └── runtime_validator.py
│   │   ├── schemas/            # Typed contracts (Pydantic models)
│   │   │   ├── __init__.py
│   │   │   ├── ir.py
│   │   │   ├── db.py
│   │   │   ├── api.py
│   │   │   ├── ui.py
│   │   │   ├── auth.py
│   │   │   └── graph.py
│   │   └── main.py             # Entrypoint
│   ├── tests/                  # Evaluation framework
│   │   ├── benchmarks/
│   │   ├── unit/
│   │   └── integration/
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/                   # UI for compiler monitoring/interaction
│   └── (Next.js/Tailwind workspace)
└── README.md
```

## 3. Pipeline Stages
1. **Intent Extraction**: Parses the raw natural language prompt. Extends clarity, extracts feature lists, user roles, and constraints. Asks clarification questions if ambiguous.
2. **Intermediate Representation (IR)**: Normalizes extracted intent into a unified IR format.
3. **System Design**: Translates the IR into high-level system components (Models, Pages, Roles).
4. **DB Generator**: Generates specific database schema structures, fields, and relationships.
5. **API Generator**: Generates API endpoints, HTTP methods, route parameters, and links to DB schemas.
6. **UI Generator**: Generates specific UI components, forms, tables, and API bindings.
7. **Auth Generator**: Defines roles, permissions, and secures API routes/UI elements.
8. **Dependency Linker**: Connects DB, API, UI, and Auth components into a Directed Acyclic Graph (DAG) using `NetworkX`.
9. **Validation Engine**: Runs schema checks, graph resolution checks, and cross-layer consistency validation.
10. **Repair Engine**: Detects validation failures, identifies the specific node/layer, constructs a focused repair context, and regenerates only the failed component.
11. **Runtime Executor**: Converts the valid configuration into dynamic FastAPI routers and in-memory SQLAlchemy models to execute CRUD tests.

## 4. Typed Contracts & Interfaces
All pipeline stages implement a base contract, receiving an immutable `CompilerState` and returning a specific Pydantic `StageOutput`.

```python
from abc import ABC, abstractmethod
from app.schemas.state import CompilerState
from pydantic import BaseModel

class PipelineStage(ABC):
    @abstractmethod
    def execute(self, state: CompilerState) -> BaseModel:
        pass
```

## 5. Pydantic Schemas (Examples)
Strict schema enforcement to guarantee typed structured JSON objects.

```python
from pydantic import BaseModel, Field
from typing import List, Optional

class DBField(BaseModel):
    name: str = Field(..., description="Name of the database column")
    type: str = Field(..., description="Data type (e.g., String, Integer, Boolean)")
    primary_key: bool = False
    foreign_key: Optional[str] = None

class DBModel(BaseModel):
    name: str
    fields: List[DBField]

class APIEndpoint(BaseModel):
    path: str
    method: str
    depends_on_db: str
    required_role: Optional[str] = None

class UIComponent(BaseModel):
    id: str
    type: str
    binds_to_api: Optional[str] = None
```

## 6. Execution Flow
```mermaid
graph TD
    A[Intent Extraction] --> B[IR Generation]
    B --> C[System Design]
    C --> D[DB Gen]
    C --> E[API Gen]
    C --> F[UI Gen]
    C --> G[Auth Gen]
    D --> H[Dependency Linker]
    E --> H
    F --> H
    G --> H
    H --> I[Validation Engine]
    I -->|Fail| J[Repair Engine]
    J --> I
    I -->|Pass| K[Runtime Executor]
    K -->|Fail| J
    K -->|Pass| L[Final Config]
```

## 7. Dependency Graph Model
Uses `NetworkX` to model relationships.
- **Nodes**: Atomic objects (e.g., `DB_User`, `API_POST_Users`).
- **Edges**: Directed relationships (e.g., `API_POST_Users` -> `DB_User`).
- **Purpose**: Enables cascading invalidation and localized repair context mapping.

## 8. Validation Architecture
- **Schema Validation**: Pydantic models automatically reject invalid types and hallucinated fields.
- **Cross-Layer Validation**: Ensures references match (e.g., API endpoint `depends_on_db` matches an existing `DBModel`).
- **Logical Validation**: Ensures necessary logic is covered (e.g., A "User Dashboard" UI component has corresponding GET routes).
- **Graph Validation**: Checks for cyclic dependencies and dangling references in the `NetworkX` graph.

## 9. Repair Architecture
- **Isolation**: When a component fails validation, the error is mapped to a specific node in the dependency graph.
- **Context Construction**: The Repair Engine gathers only the dependencies of the failed node (e.g., if UI fails, gather its bound API endpoints).
- **Targeted Generation**: A repair prompt is sent to the LLM containing the specific component, the validation error message, and the scoped context.
- **Integration**: The newly generated component replaces the old one, and the pipeline re-runs the Validation Engine.
