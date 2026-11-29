# FORTRESS DATA

**A Data Engineering and Applied AI platform for public defense logistics, administrative data, and procurement intelligence.**

<p align="center">
  <strong>Python · PostgreSQL · Apache Airflow · Docker · Data Quality · Applied AI</strong>
</p>

---

## Overview

FORTRESS DATA is an engineering portfolio project focused on transforming public and clearly identified synthetic datasets into reliable, traceable analytical assets.

The platform combines modular data pipelines, database integration, workflow orchestration, data quality controls, and initial AI agent components.

The project uses public information and synthetic datasets only. It does not process classified, operationally sensitive, or restricted military information.

## Core Capabilities

- Modular Python data engineering architecture.
- Bronze, Silver, and Gold data processing layers.
- PSC-EB dataset ingestion and transformation.
- Data validation, duplicate identification, and reconciliation.
- PostgreSQL persistence and database migrations.
- Source dataset versioning and SHA-256 fingerprinting.
- Apache Airflow workflow orchestration.
- Docker-based local development infrastructure.
- Initial AI agents and controlled tool components.
- Logging, metrics, and automated quality checks.

## Architecture

```text
FORTRESS DATA
│
├── Data Engineering
│   ├── Ingestion
│   ├── Bronze / Silver / Gold
│   ├── Validation
│   └── Reconciliation
│
├── Orchestration
│   └── Apache Airflow DAG
│
├── Application
│   └── Analytics Use Cases
│
├── AI
│   ├── Agents
│   ├── Intent Routing
│   └── Tools
│
└── Infrastructure
    ├── PostgreSQL
    ├── Docker
    ├── Repositories
    └── Observability
```

## Data Engineering Pipeline

The initial implemented pipeline processes the PSC-EB dataset.

| Layer | Responsibility |
|---|---|
| Bronze | Source data ingestion and preservation |
| Silver | Standardization, validation, and duplicate identification |
| Gold | Aggregated analytical datasets |

### Implemented processing

- Brazilian CSV parsing (`cp1252`, semicolon delimiter).
- Brazilian financial value parsing using Python `Decimal`.
- Source schema validation.
- Preservation of original source records.
- Exact duplicate identification without automatic deletion.
- Aggregations by year, state, and military organization.
- Data quality reports and reconciliation.
- PostgreSQL loading and source version metadata.

### Dataset processing results

| Metric | Result |
|---|---:|
| Source records | 6,479 |
| Distinct record signatures | 6,288 |
| Exact duplicate groups | 126 |
| Excess records in duplicate groups | 191 |
| States analyzed | 27 |
| Organizations analyzed | 463 |
| Annual periods analyzed | 9 |
| Published financial field total | R$ 48,148,490.30 |

**Data interpretation:** The financial figure is the sum of the source dataset's published `Valor total` field. It is not an audited expenditure or confirmed executed budget. Duplicate records are preserved and flagged.

The source dataset and processed outputs are maintained locally and excluded from Git while source provenance and redistribution conditions remain under review.

## Database and Source Versioning

The project uses PostgreSQL for persistent analytical data.

Implemented database capabilities include:

- Database connection management.
- Schema migrations.
- PSC-EB analytical data persistence.
- Database reconciliation.
- Source version metadata.
- SHA-256 source fingerprinting.
- Idempotent loading checks.

## Workflow Orchestration

Apache Airflow orchestrates the local data pipeline through the `fortress_data_pipeline` DAG.

The workflow includes six tasks:

1. `validate_bronze`
2. `transform_silver`
3. `build_gold_files`
4. `load_silver_database`
5. `load_gold_database`
6. `quality_gate`

The quality gate runs Python compilation checks, automated tests, Ruff, and source version comparison.

A complete local DAG execution has been validated successfully.

**Development note:** Airflow currently uses SQLite for its metadata database in the local environment. This is a development configuration, not a production deployment architecture.

## Technology Stack

| Area | Technologies |
|---|---|
| Language | Python 3.14 |
| Database | PostgreSQL 17 |
| Orchestration | Apache Airflow 3.4 |
| Infrastructure | Docker, Docker Compose |
| Data Processing | Python CSV, Decimal |
| Testing | Pytest |
| Code Quality | Ruff |
| Packaging | Setuptools |
| CI | GitHub Actions |
| AI Components | Python-based agents and tools |

## Quality and Testing

The project includes automated tests covering:

- Domain and application rules.
- PSC-EB ingestion and Silver processing.
- Gold aggregation.
- Data reconciliation.
- Database connectivity.
- AI intent routing and agent components.
- Observability components.
- Analytical use cases and tools.
- Source version comparison.

### Latest local validation

- **91 automated tests passed.**
- **Ruff checks passed.**
- **Airflow DAG execution completed successfully.**
- **PostgreSQL reconciliation checks passed.**

GitHub Actions is configured to run Ruff and Pytest on pushes and pull requests targeting `main` or `master`.

These results represent local development validation, not production certification.
