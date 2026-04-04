# Sprint v1 PRD - Project VERIDIAN

## Sprint Overview

Sprint v1 delivers the **full end-to-end document processing pipeline** running locally via docker-compose. A user uploads a document photo through a bare-bones web page, it flows to S3 → SQS Ingestion Queue → Ingestion Lambda (image QA + classification) → SQS Processing Queue → LangGraph Orchestrator (AI extraction → validation → 3-way matching) → results stored in PostgreSQL. Terraform modules are provided for core AWS infrastructure deployment.

## Goals

- [ ] Working local dev environment: `docker-compose up` runs Postgres, LocalStack (S3 + SQS), API, Ingestion worker, and LangGraph orchestrator
- [ ] Full pipeline: upload → S3 → queue → image QA → classify → extract (Bedrock stub) → validate → match → store
- [ ] Minimal database schema: critical-path tables (documents, users, suppliers, materials, tally_sheets, invoices, invoice_line_items, delivery_slips)
- [ ] Terraform modules for core AWS resources (VPC, Aurora Serverless v2, S3, SQS, Lambda, API Gateway, ECR)
- [ ] Bare-bones upload web page to test the flow end-to-end

## User Stories

1. **As a warehouse operator**, I want to upload a photo of a tally sheet via a web page, so that it enters the automated processing pipeline.
2. **As the system**, I want to validate image quality and classify document type before processing, so that only valid, categorized documents enter the AI pipeline.
3. **As the LangGraph orchestrator**, I want to extract structured JSON from documents, validate math integrity, and perform 3-way matching, so that invoices are automatically reconciled.
4. **As a developer**, I want to run `docker-compose up` and have the full pipeline working locally, so that I can develop and test without an AWS account.
5. **As an infrastructure engineer**, I want Terraform modules for the core AWS stack, so that I can provision the production environment when ready.

## Technical Architecture

### Tech Stack

| Layer | Technology |
|---|---|
| API | FastAPI + Mangum (Lambda adapter) |
| Ingestion | Python Lambda handler (SQS trigger) |
| Orchestrator | LangGraph on ECS Fargate (local: Docker container) |
| Database | PostgreSQL 16 + pgvector (local: Docker, AWS: Aurora Serverless v2) |
| Object Storage | S3 (local: LocalStack) |
| Queue | SQS (local: LocalStack) |
| AI Extraction | Amazon Bedrock Claude Sonnet (local: **stubbed with mock responses**) |
| Frontend | Single-page HTML + vanilla JS (no framework) |
| IaC | Terraform modules |
| Local Dev | docker-compose + LocalStack |

### Component Diagram

```
┌────────────────────────────────────────────────────────────────┐
│  LOCAL DEV (docker-compose)                                    │
│                                                                │
│  ┌──────────┐     ┌──────────────┐     ┌──────────────────┐   │
│  │ Upload   │────▶│ API Service  │────▶│ LocalStack       │   │
│  │ Page     │     │ (FastAPI)    │     │ ┌──────────────┐ │   │
│  │ (HTML)   │     │ :8000        │     │ │ S3 Bucket    │ │   │
│  └──────────┘     └──────┬───────┘     │ │ SQS Queues   │ │   │
│                          │             │ └──────────────┘ │   │
│                          │             └────────┬─────────┘   │
│                          │                      │             │
│                          ▼                      ▼             │
│                   ┌──────────────┐     ┌──────────────────┐   │
│                   │ PostgreSQL   │     │ Ingestion Worker │   │
│                   │ + pgvector   │◀────│ (SQS consumer)   │   │
│                   │ :5432        │     │ Image QA +       │   │
│                   │              │     │ Classification   │   │
│                   │              │     └────────┬─────────┘   │
│                   │              │              │             │
│                   │              │              ▼             │
│                   │              │     ┌──────────────────┐   │
│                   │              │◀────│ LangGraph        │   │
│                   │              │     │ Orchestrator     │   │
│                   │              │     │ (SQS consumer)   │   │
│                   │              │     │ Extract→Validate │   │
│                   │              │     │ →Match           │   │
│                   └──────────────┘     └──────────────────┘   │
│                                                                │
└────────────────────────────────────────────────────────────────┘
```

### Data Flow

```
1. User selects file on upload page
2. Browser → POST /v1/documents/upload/presign → gets {document_id, upload_url}
3. Browser → PUT file to S3 presigned URL
4. Browser → POST /v1/documents/upload/confirm → API verifies S3, sends SQS message
5. Ingestion worker picks up from veridian-ingestion-queue
   a. Downloads image from S3
   b. Image quality check (resolution, blur, brightness)
   c. Document classification (Bedrock stub: returns type based on filename hint)
   d. Sends to veridian-processing-queue
6. LangGraph orchestrator picks up from veridian-processing-queue
   a. Extract node: calls Bedrock (stub returns mock JSON)
   b. Confidence check node: flags fields < 0.7
   c. Validate node: runs deterministic math rules (TS-001/002/003, INV-001/002/003/004)
   d. Store node: persists extraction results to PostgreSQL
   e. Match node (invoices only): 3-way match against tally sheets + price list
7. Document status updated to "completed" (or "exception")
8. Upload page polls GET /v1/documents/{id}/status to show progress
```

### Minimal Database Schema (v1)

| Table | Purpose | Key Fields |
|---|---|---|
| `users` | System users (seeded with test user) | id, email, password_hash, role, display_name |
| `suppliers` | Supplier master data | id, supplier_code, supplier_name |
| `materials` | Material catalog | id, material_code, material_type, material_form |
| `documents` | Document metadata + pipeline tracking | id, document_type, source, s3_key, status (14-state lifecycle), image_quality_score |
| `tally_sheets` | Extracted tally sheet data | id, document_id, date, supplier_id, weights, validation_status |
| `invoices` | Extracted invoice data | id, document_id, invoice_number, subtotal, tax, total, match_status |
| `invoice_line_items` | Invoice line items | id, invoice_id, material_id, quantity_kg, unit_price_jpy, amount_jpy |
| `delivery_slips` | Extracted delivery slip data | id, document_id, delivery_date, delivered_weight_kg |

> Tables deferred to v2: `price_list`, `match_records`, `yield_records`, `audit_logs`, `exception_queue`

### Bedrock Stub Strategy (Local Dev)

Since LocalStack does not emulate Amazon Bedrock, extraction and classification use **stub responses** locally:

- **Classification stub:** Returns document type based on filename convention (e.g., `tally_*.jpg` → `tally_sheet`, `invoice_*.pdf` → `invoice`, else → `delivery_slip`)
- **Extraction stub:** Returns hardcoded JSON matching the PRD document type schemas with realistic test data and confidence scores (mix of high/medium/low)
- **Environment switch:** `BEDROCK_ENABLED=false` (local) vs `BEDROCK_ENABLED=true` (AWS). When enabled, real Bedrock calls are made.

## Out of Scope (v1)

- Full authentication with MFA and RBAC enforcement (v1 uses a hardcoded test user JWT)
- Email ingestion (SES)
- WebSocket real-time status updates (v1 uses polling)
- HITL pause/resume mechanism
- Audit logging and exception queue tables
- WAF, CloudWatch monitoring, X-Ray tracing, CloudFront
- Staging/production Terraform environments
- Unit tests and integration tests (v2)
- Frontend framework (Next.js) — v1 uses plain HTML

## Dependencies

- Python 3.12+
- Docker + Docker Compose
- Terraform CLI (for infrastructure tasks)
- No AWS account required for local development
- Reference: [PRD.md](../../PRD.md) for functional requirements, [TDD.md](../../TDD.md) for technical specifications
