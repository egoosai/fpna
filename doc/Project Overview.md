---
created: 2026-12-08T10:26
updated: 2026-12-08T12:32
---
## Platform Architecture
```mermaid
flowchart TB

    subgraph DS["Data Sources"]
        SAP["SAP"]
        MES["MES"]
        OA["OA"]
        DJ["Web Forms"]
        EXCEL["Excel Upload"]
    end

    subgraph ING["Data Ingestion"]
        DLT["Python / dlt"]
        ADMIN["Django Admin (Unfold)"]
        ORM["Django ORM"]
    end

    subgraph PG["PostgreSQL"]
        subgraph OP["Django Schema"]
            BUDGET["Budget Data"]
            COLLECTION["Collection Data"]
            WORKFLOW["Workflow Data"]
        end

        subgraph RAW["Raw Schemas"]
            RAW_SAP["Raw SAP"]
            RAW_MES["Raw MES"]
            RAW_OA["Raw OA"]
        end

        subgraph SIMDB["Simulation Schema"]
            SCENARIO["Simulation Scenarios"]
            CONFIG["Model Configuration"]
            PARAM["Simulation Parameters"]
            RESULTS["Simulation Results"]
        end

        subgraph MARTS["Analytics Schemas"]
            STG["Staging"]
            INT["Intermediate"]
            MART["Marts"]
        end
    end

    subgraph TRANS["Data Transformation"]
        DBT["dbt"]
    end

    subgraph ORCH["Task Orchestration"]
        AIRFLOW["Airflow（后续引入）"]
    end

    subgraph ASYNC["Django Background Tasks（按需引入）"]
        REDIS["Redis（消息代理）"]
        CELERY["Celery Worker"]
    end

    subgraph SEM["Company Semantic Layer"]
        CUBE["Cube"]
        METRICS["Metrics / Dimensions / Relationships"]
        CUBE --- METRICS
    end

    subgraph APP["Application & Analytics Layer"]
        SUPERSET["Superset"]
        DJANGO["Django Business Service"]
        AI["AI Analysis"]
    end

    subgraph SIM["Simulation Platform"]
        SIM_MANAGER["Scenario & Model Management"]

        subgraph ENGINES["Simulation Engines"]
            SD["System Dynamics<br/>系统动力学<br/>BPTK-Py"]
            MC["Monte Carlo<br/>蒙特卡洛模拟<br/>NumPy + SciPy"]
        end

        SIM_RESULT["Simulation Result Analysis"]
    end

    AIRFLOW -. 调度 .-> DLT
    AIRFLOW -. 调度 .-> DBT

    SAP --> DLT
    MES --> DLT
    OA --> DLT

    DLT --> RAW_SAP
    DLT --> RAW_MES
    DLT --> RAW_OA

    DJ --> ADMIN
    EXCEL --> ADMIN
    ADMIN --> ORM
    ADMIN -. 大批量 Excel 导入任务 .-> REDIS
    REDIS -. 投递任务 .-> CELERY
    CELERY -. 校验后写入 .-> ORM

    ORM --> BUDGET
    ORM --> COLLECTION
    ORM --> WORKFLOW

    RAW_SAP --> DBT
    RAW_MES --> DBT
    RAW_OA --> DBT

    BUDGET --> DBT
    COLLECTION --> DBT

    DBT --> STG
    STG --> INT
    INT --> MART

    MART --> CUBE

    CUBE --> SUPERSET
    CUBE --> DJANGO
    CUBE --> AI
    CUBE --> SIM_MANAGER

    SIM_MANAGER --> SCENARIO
    SIM_MANAGER --> CONFIG
    SIM_MANAGER --> PARAM

    SIM_MANAGER --> SD
    SIM_MANAGER --> MC

    SD --> SIM_RESULT
    MC --> SIM_RESULT

    SIM_RESULT --> RESULTS
    RESULTS --> DBT

    classDef source fill:#e8f1fb,stroke:#4472a8,color:#222;
    classDef database fill:#e9f3e9,stroke:#548b54,color:#222;
    classDef semantic fill:#fff2cc,stroke:#bf9000,color:#222;
    classDef application fill:#fce4d6,stroke:#c65911,color:#222;
    classDef simulation fill:#e4dfec,stroke:#8064a2,color:#222;

    class SAP,MES,OA,DJ,EXCEL source;
    class BUDGET,COLLECTION,WORKFLOW,RAW_SAP,RAW_MES,RAW_OA,STG,INT,MART,SCENARIO,CONFIG,PARAM,RESULTS database;
    class CUBE,METRICS semantic;
    class SUPERSET,DJANGO,AI application;
    class SIM_MANAGER,SD,MC,SIM_RESULT simulation;
```
## Implementation Roadmap
### Phase 1: [[SAP Analytics for a Single Factory]]
```mermaid
flowchart LR
    SAP["SAP"] --> DLT["Python / dlt"]
    DLT --> RAW["Raw Schemas"]
    RAW --> DBT["dbt"]
    DBT --> ANALYTICS["Analytics Schemas"]
    ANALYTICS --> CUBE["Cube（可选）"]
    CUBE --> SUPERSET["Superset"]
```

### Phase 2: [[Business Data Collection and Analytics for a Single Factory]]

Use Django to collect key business data not captured in existing systems. Budget collection is one use case.

```mermaid
flowchart LR
    FORM["Web Forms"] --> ADMIN["Django Admin（Unfold）"]
    EXCEL["Excel Upload"] --> ADMIN
    ADMIN --> ORM["Django ORM"]
    ORM --> DJANGO_SCHEMA["Django Schema"]
    DJANGO_SCHEMA --> DBT["dbt"]
    DBT --> ANALYTICS["Analytics Schemas"]
    ANALYTICS --> CUBE["Cube"]
    CUBE --> SUPERSET["Superset"]
    CUBE --> SERVICE["Django Business Service"]
```

### Phase 3: Simulation-Enabled Decision Support
### Phase 4: Multi-Factory Expansion
