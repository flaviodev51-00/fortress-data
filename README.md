# FORTRESS AI

**An AI-powered platform for public defense logistics, administrative data intelligence, and procurement analytics.**

<p align="center">
  <strong>Data Engineering · Applied AI · RAG · AI Agents · Analytics</strong>
</p>

---

## Overview

FORTRESS AI is an engineering project designed to transform public and clearly identified synthetic datasets into reliable intelligence products.

The platform aims to combine data engineering, analytical processing, retrieval-augmented generation (RAG), and AI agents to support evidence-based analysis of logistics, administrative processes, and public procurement information.

The project uses public information and synthetic datasets only. It does not process classified, operationally sensitive, or restricted military information.

## Project Goals

- Build reliable and reproducible data pipelines.
- Integrate structured datasets and public documents.
- Provide analytical insights through APIs.
- Enable document retrieval and grounded AI responses.
- Develop specialized AI agents with controlled tool access.
- Evaluate AI output quality, traceability, and reliability.

## Architecture

The platform follows a modular architecture with separated responsibilities.

```text
FORTRESS AI
│
├── Data Engineering
│   ├── Ingestion
│   ├── Validation
│   └── Bronze / Silver / Gold
│
├── Domain
│   ├── Logistics
│   ├── Documents
│   └── Maintenance
│
├── Application
│   ├── Use Cases
│   └── Interfaces
│
├── AI
│   ├── RAG
│   ├── Agents
│   ├── Prompts
│   └── Evaluation
│
└── Infrastructure
    ├── Database
    ├── LLM Integration
    ├── Repositories
    └── Observability
```

## Data Engineering Pipeline

The initial implemented pipeline processes the PSC-EB dataset.

| Layer | Responsibility |
|---|---|
| Bronze | Original source data |
| Silver | Standardization, validation, and duplicate identification |
| Gold | Aggregated analytical datasets |

### Implemented capabilities

- Brazilian CSV parsing (`cp1252`, semicolon delimiter).
- Brazilian financial value parsing using Python `Decimal`.
- Source schema validation.
- Preservation of original workload values.
- Exact duplicate identification without automatic deletion.
- Aggregations by year, state, and military organization.
- Data quality reports.
- Financial and record-count reconciliation.

### Initial processing results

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

The source dataset and processed outputs are currently maintained locally and excluded from Git until source provenance and redistribution conditions are verified.

## Technology Stack

| Area | Technologies |
|---|---|
| Language | Python 3.14 |
| Testing | Pytest |
| Code Quality | Ruff |
| Packaging | Setuptools |
| CI | GitHub Actions |
| Data Processing | Python CSV, Decimal |
| Future API | FastAPI |
| Future AI | RAG, LLMs, AI Agents |
| Future Infrastructure | PostgreSQL, Docker |

## Quality and Testing

The project currently includes automated unit tests for:

- Inventory domain rules.
- Package configuration.
- PSC-EB data ingestion.
- Silver processing.
- Gold aggregation.
- Data reconciliation.

Latest local validation:

- **24 automated tests passed.**
- **Ruff checks passed.**
- **11 reconciliation checks passed.**

GitHub Actions is configured to run Ruff and Pytest on pushes and pull requests targeting `main` or `master`.

## Repository Structure

```text
.
├── .github/
│   └── workflows/
│       └── tests.yml
├── src/
│   └── fortress/
│       ├── ai/
│       ├── application/
│       ├── data/
│       ├── domain/
│       ├── infrastructure/
│       └── quality/
├── tests/
│   └── unit/
├── datasets/          # Local data, excluded from Git
├── .env.example
├── .gitignore
├── pyproject.toml
└── README.md
```

## Local Development

### Requirements

- Python 3.14+
- Git

### Setup

```bash
git clone <YOUR_REPOSITORY_URL>
cd fortress-ai

python -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -e ".[dev]"
```

### Run quality checks

```bash
ruff check src tests
pytest -v
```

## Roadmap

- [x] Initial modular project structure
- [x] PSC-EB ingestion pipeline
- [x] Bronze, Silver, and Gold processing
- [x] Duplicate identification and preservation
- [x] Data reconciliation
- [x] Unit testing foundation
- [x] GitHub Actions CI configuration
- [ ] Document source provenance and data licensing
- [ ] PostgreSQL integration
- [ ] Analytical API with FastAPI
- [ ] Document ingestion and processing
- [ ] Retrieval-Augmented Generation (RAG)
- [ ] Vector search and hybrid retrieval
- [ ] Specialized AI agents
- [ ] AI evaluation framework
- [ ] Observability and deployment

## Engineering Principles

- Reproducibility
- Data lineage and traceability
- Explicit data quality rules
- Test-driven validation
- Secure configuration management
- Modular architecture
- Grounded and evaluable AI outputs

## Project Status

**Current phase:** Data Engineering Foundation.

FORTRESS AI is an evolving engineering portfolio project. Components marked as future work are architectural plans, not completed production capabilities.
