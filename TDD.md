# Technical Design Document (TDD) - Project VERIDIAN

| Field | Detail |
|---|---|
| **Project Name** | Project VERIDIAN (Veritas & Viridian) |
| **Document Type** | Technical Design Document |
| **Architecture Lead** | David B - Senior AI Solution Architect / CTO |
| **Date** | April 2026 |
| **Version** | 2.0 (Serverless-Optimized Edition) |

---

## 1. System Architecture Overview

Project VERIDIAN follows a **serverless-first microservices architecture** deployed on AWS, using an event-driven pipeline orchestrated by LangGraph. The system is designed for **budget optimization** — using AWS Lambda for event-driven workloads, Aurora Serverless v2 for the database, and ECS Fargate (scale-to-zero) only where long-running processes are required. All document ingestion flows through a robust multi-stage queue system to decouple user-facing uploads from heavy AI processing.

### Design Principles

- **Serverless by default:** Use Lambda for short-lived, event-driven functions (API, ingestion). Use ECS Fargate only for the LangGraph orchestrator which requires long-running process state.
- **Pay-per-use:** Aurora Serverless v2 scales ACUs on demand. Lambda bills per invocation. ECS Fargate orchestrator scales to 0 desired tasks when idle.
- **No always-on compute for low-traffic periods:** The system processes ~50-500 documents/day. Most hours of the day have zero activity.

```
┌──────────────────────────────────────────────────────────────────────────┐
│                    VERIDIAN ARCHITECTURE (Serverless-First)               │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌───────────────────────────────────────────────────┐                   │
│  │              INGESTION LAYER                       │                   │
│  │                                                   │                   │
│  │  ┌──────────┐    ┌─────────────┐                  │                   │
│  │  │  Web UI / │    │ API Gateway │                  │                   │
│  │  │  Mobile   │───▶│ HTTP API    │                  │                   │
│  │  │  Camera   │    │ + Lambda    │                  │                   │
│  │  └──────────┘    └──────┬──────┘                  │                   │
│  │                         │                          │                   │
│  │           ┌─────────────┼──────────────┐           │                   │
│  │           ▼             ▼              ▼           │                   │
│  │  ┌──────────────┐ ┌──────────┐ ┌────────────┐    │                   │
│  │  │  S3 Bucket   │ │ Document │ │ SQS        │    │                   │
│  │  │  (Raw Docs)  │ │ Record   │ │ Ingestion  │    │                   │
│  │  │  Presigned   │ │ (PG)     │ │ Queue      │    │                   │
│  │  │  URL Upload  │ │          │ │            │    │                   │
│  │  └──────────────┘ └──────────┘ └─────┬──────┘    │                   │
│  │                                      │            │                   │
│  │  ┌──────────┐    ┌──────────────┐    │            │                   │
│  │  │  Email   │───▶│  SES → S3    │────┘            │                   │
│  │  │  Inbox   │    │  → SQS       │                 │                   │
│  │  └──────────┘    └──────────────┘                 │                   │
│  └───────────────────────────┬───────────────────────┘                   │
│                              ▼                                           │
│                    ┌──────────────────┐                                   │
│                    │  Ingestion       │                                   │
│                    │  Lambda          │──▶ Quality fail ──▶ Exception Q   │
│                    │  (Image QA +     │                                   │
│                    │   Classification)│                                   │
│                    │  [SQS Trigger]   │                                   │
│                    └────────┬─────────┘                                   │
│                             ▼                                            │
│                    ┌──────────────────┐                                   │
│                    │  SQS Processing  │    ┌──────────────┐              │
│                    │  Queue           │    │  SQS DLQ     │              │
│                    │                  │───▶│  (Dead       │              │
│                    └────────┬─────────┘    │   Letter)    │              │
│                             ▼              └──────────────┘              │
│  ┌──────────────────────────────────────────────────────────┐            │
│  │              PROCESSING LAYER (LangGraph)                 │            │
│  │                                                          │            │
│  │  ┌──────────────────┐                                    │            │
│  │  │  LangGraph       │                                    │            │
│  │  │  Orchestrator    │                                    │            │
│  │  │  (ECS Fargate    │                                    │            │
│  │  │   scale-to-zero) │                                    │            │
│  │  └────────┬─────────┘                                    │            │
│  │    ┌──────┼──────────────┐                               │            │
│  │    ▼      ▼              ▼                               │            │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐                 │            │
│  │  │Extract   │ │Validate  │ │Match     │                 │            │
│  │  │(Bedrock) │ │(Logic)   │ │(Logic)   │                 │            │
│  │  └──────────┘ └──────────┘ └──────────┘                 │            │
│  └──────────────────────────────────────────────────────────┘            │
│                              │                                           │
│                              ▼                                           │
│                    ┌──────────────────────────────────┐                   │
│                    │  Aurora Serverless v2 (PostgreSQL) │                   │
│                    │  + pgvector                        │                   │
│                    └──────────────────────────────────┘                   │
│                              │                                           │
│                              ▼                                           │
│                    ┌──────────────────┐                                   │
│                    │  HITL Dashboard   │                                   │
│                    │  (Next.js on S3   │                                   │
│                    │   + CloudFront)   │                                   │
│                    └──────────────────┘                                   │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Service Architecture

### 2.1 Service Inventory

| Service | Responsibility | Runtime | Trigger | Scaling |
|---|---|---|---|---|
| **API Service** | REST API serving the HITL dashboard, document upload endpoints, presigned URL generation, and external integrations | **Lambda** (via Mangum adapter) behind **API Gateway HTTP API** | HTTP request | Automatic (Lambda concurrency) |
| **Ingestion Service** | Validates image quality (blur, resolution, file integrity), classifies document type via Bedrock, updates document status in PostgreSQL, and enqueues validated documents to the Processing Queue | **Lambda** | **SQS Ingestion Queue trigger** | Automatic (SQS batch size) |
| **LangGraph Orchestrator** | Coordinates the end-to-end document processing pipeline as an agentic workflow. Internally calls extraction (Bedrock), validation (deterministic logic), and matching (3-way comparison) as pipeline nodes — these are **code modules within the orchestrator**, not separate services | **ECS Fargate** (scale-to-zero) | SQS Processing Queue | 0 → 4 tasks based on SQS depth |
| **DLQ Processor** | Reads dead letter queue messages, marks documents as failed, alerts operations team | **Lambda** | CloudWatch Events (every 5 min) | N/A |
| **Notification Service** | Sends alerts for exceptions, match failures, system events, and real-time upload status updates via WebSocket | **Lambda** + API GW WebSocket | EventBridge | Automatic |

> **Note on Extraction, Validation, and Matching:** These are **not separate services**. They are code modules (Python packages) invoked as nodes within the LangGraph Orchestrator's pipeline graph. This eliminates 3 always-on ECS services from the original architecture.

### 2.2 Inter-Service Communication

| Pattern | Technology | Use Case |
|---|---|---|
| Async messaging (Stage 1) | Amazon SQS — `veridian-ingestion-queue` | API Lambda → Ingestion Lambda (upload received, needs QA + classification) |
| Async messaging (Stage 2) | Amazon SQS — `veridian-processing-queue` | Ingestion Lambda → LangGraph Orchestrator (validated, ready for AI extraction) |
| Dead letter queue | Amazon SQS — `veridian-ingestion-dlq`, `veridian-processing-dlq` | Poison messages after max retries; monitored with CloudWatch alarms |
| Event-driven | Amazon EventBridge | Cross-service notifications (e.g., upload status change, match completed, exception raised) |
| Real-time push | API Gateway WebSocket + EventBridge | Push document status updates to connected dashboard/mobile clients |
| Sync REST | API Gateway HTTP API → Lambda | Dashboard API calls to backend |
| State management | LangGraph checkpointing (PostgreSQL) | Orchestrator state persistence across HITL pauses |

---

## 3. Infrastructure Architecture

### 3.1 AWS Resource Map

| Resource | Service | Configuration |
|---|---|---|
| **VPC** | Amazon VPC | 10.0.0.0/16, 3 AZs (ap-northeast-1a, 1c, 1d) |
| **Public Subnets** | VPC | API Gateway (managed, no subnet needed); CloudFront distribution |
| **Private Subnets** | VPC | ECS Fargate tasks, Aurora, Lambda (VPC-attached) |
| **API Gateway HTTP API** | Amazon API Gateway v2 | HTTPS API endpoint, Lambda integration, throttling, JWT authorizer — **replaces ALB** |
| **WAF** | AWS WAF | Rate limiting, SQL injection protection, geo-restriction (Japan only); attached to API Gateway |
| **ECS Cluster** | Amazon ECS (Fargate) | LangGraph Orchestrator only; **scale-to-zero** (desired count 0 when idle) |
| **Lambda Functions** | AWS Lambda | API service (via Mangum), Ingestion service (SQS trigger), DLQ processor, Notification service |
| **ECR** | Amazon ECR | Container images for ECS orchestrator + Lambda container images |
| **Aurora Serverless v2** | Amazon Aurora PostgreSQL | PostgreSQL 16 compatible, **0.5–8 ACU** (scales on demand), Multi-AZ, encrypted, pgvector extension |
| **S3 - Raw Documents** | Amazon S3 | `veridian-raw-documents-{env}`; lifecycle: Standard → IA (90d) → Glacier (365d) |
| **S3 - Processed Data** | Amazon S3 | `veridian-processed-{env}`; stores extraction results and reports |
| **SQS — Ingestion Queue** | Amazon SQS (Standard) | `veridian-ingestion-queue`; visibility timeout 120s; message retention 4 days; max receive count 3 before DLQ; **Lambda trigger** with batch size 1 |
| **SQS — Processing Queue** | Amazon SQS (Standard) | `veridian-processing-queue`; visibility timeout 300s (accounts for Bedrock latency); message retention 4 days; max receive count 3 before DLQ; **ECS auto-scaling trigger** |
| **SQS — Ingestion DLQ** | Amazon SQS | `veridian-ingestion-dlq`; message retention 14 days; CloudWatch alarm on depth > 0 |
| **SQS — Processing DLQ** | Amazon SQS | `veridian-processing-dlq`; message retention 14 days; CloudWatch alarm on depth > 0 |
| **EventBridge** | Amazon EventBridge | Custom event bus `veridian-events` |
| **Secrets Manager** | AWS Secrets Manager | DB credentials, API keys, Bedrock configuration |
| **CloudWatch** | Amazon CloudWatch | Logs, metrics, alarms, dashboards |
| **X-Ray** | AWS X-Ray | Distributed tracing across all services |
| **SES** | Amazon SES | Inbound email processing for invoice ingestion |
| **Route 53** | Amazon Route 53 | DNS management for application domain |
| **ACM** | AWS Certificate Manager | TLS certificates for ALB |
| **Bedrock** | Amazon Bedrock | Claude Sonnet model access; zero data retention enabled |

### 3.2 Network Architecture

```
Internet
    │
    ▼
┌─────────────────────────────┐
│  Route 53 (DNS)             │
│  ACM (TLS Certificate)      │
└──────────┬──────────────────┘
           ▼
┌─────────────────────────────┐
│  CloudFront (Frontend CDN)  │──▶ S3 (Static Assets)
└──────────┬──────────────────┘
           │
           ▼
┌─────────────────────────────┐
│  API Gateway HTTP API       │
│  - HTTPS endpoint           │
│  - WAF attached             │
│  - JWT Authorizer           │
└──────────┬──────────────────┘
           ▼
┌─────────────────────────────────────────────────┐
│  Lambda Functions (VPC-attached)                 │
│  ┌─────────────┐  ┌─────────────┐               │
│  │ API Lambda  │  │ Ingestion   │               │
│  │ (FastAPI    │  │ Lambda      │               │
│  │  + Mangum)  │  │ (SQS Trig.) │               │
│  └──────┬──────┘  └──────┬──────┘               │
│         │                │                       │
│  Private Subnets         │                       │
│  ┌─────────────────────────────┐                 │
│  │  ECS Fargate (Orchestrator) │                 │
│  │  Scale-to-zero              │                 │
│  └──────┬──────────────────────┘                 │
│         ▼                                        │
│  ┌─────────────────────────────┐                 │
│  │  Aurora Serverless v2       │                 │
│  │  PostgreSQL (Multi-AZ)      │                 │
│  └─────────────────────────────┘                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │  SQS     │  │  S3 (VPC │  │ Bedrock  │       │
│  │          │  │  Endpoint)│  │ (VPC EP) │       │
│  └──────────┘  └──────────┘  └──────────┘       │
└─────────────────────────────────────────────────┘
```

### 3.3 Compute Sizing

#### Lambda Functions

| Function | Memory | Timeout | Concurrency | Trigger |
|---|---|---|---|---|
| API Service | 1024 MB | 30 seconds | Reserved: 10 | API Gateway HTTP API |
| Ingestion Service | 2048 MB | 120 seconds | Reserved: 5 | SQS Ingestion Queue (batch size: 1) |
| DLQ Processor | 512 MB | 60 seconds | 1 | CloudWatch Events (every 5 min) |
| Notification Service | 512 MB | 30 seconds | 5 | EventBridge |

> **Lambda container images** are used (not ZIP packages) to share the same Docker base image and Python dependencies with the ECS orchestrator. This simplifies the build pipeline and ensures consistency.

#### ECS Fargate (LangGraph Orchestrator only)

| Service | CPU | Memory | Min Tasks | Max Tasks | Scaling Metric |
|---|---|---|---|---|---|
| LangGraph Orchestrator | 1024 | 2048 MB | **0** | 4 | SQS `veridian-processing-queue` ApproximateNumberOfMessagesVisible > 0 |

> **Scale-to-zero:** When the processing queue is empty, the orchestrator scales to 0 tasks ($0 compute cost). When messages arrive, Application Auto Scaling launches tasks within ~1-2 minutes. This is acceptable because documents are already queued and the pipeline is asynchronous.

### 3.4 Cost Optimization Summary

| Component | Original (TDD v1) | Serverless-Optimized | Monthly Savings |
|---|---|---|---|
| Database | RDS db.r6g.large Multi-AZ (~$680/mo) | Aurora Serverless v2 0.5-8 ACU (~$44-100/mo) | ~$580-636 |
| API Layer | ECS Fargate always-on + ALB (~$60/mo) | Lambda + API Gateway HTTP API (~$5-20/mo) | ~$40-55 |
| Ingestion | ECS Fargate always-on (~$25/mo) | Lambda SQS trigger (~$1-5/mo) | ~$20-24 |
| Processing | 5 ECS services always-on (~$150/mo) | 1 ECS service scale-to-zero (~$0-30/mo) | ~$120-150 |
| Load Balancer | ALB (~$16/mo + LCU) | API Gateway HTTP API (included above) | ~$16+ |
| NAT Gateway | 3× NAT GW (~$96/mo) | 1× NAT GW (dev) (~$32/mo) | ~$64 |
| **Total** | **~$1,030/mo** | **~$110-220/mo** | **~$810-920 (~85%)** |

---

## 4. Data Architecture

### 4.1 Database Schema (PostgreSQL)

#### 4.1.1 Core Tables

```sql
-- Suppliers master table
CREATE TABLE suppliers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    supplier_code VARCHAR(50) UNIQUE NOT NULL,
    supplier_name VARCHAR(255) NOT NULL,
    supplier_name_kana VARCHAR(255),
    contact_email VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Materials master table
CREATE TABLE materials (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    material_code VARCHAR(50) UNIQUE NOT NULL,
    material_type VARCHAR(50) NOT NULL,       -- HDPE, ABS, PP, PE, PVC
    material_form VARCHAR(50) NOT NULL,       -- カタマリ, ダンゴ, 粉砕, ペレット
    material_name_ja VARCHAR(255) NOT NULL,
    material_name_en VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Price list (supplier × material pricing)
CREATE TABLE price_list (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    supplier_id UUID NOT NULL REFERENCES suppliers(id),
    material_id UUID NOT NULL REFERENCES materials(id),
    unit_price_jpy NUMERIC(12, 2) NOT NULL,
    effective_from DATE NOT NULL,
    effective_to DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (supplier_id, material_id, effective_from)
);

-- Raw documents (metadata for S3-stored files)
-- Status lifecycle: uploaded → queued → quality_check → classifying → extracting
--                   → validating → matching → completed | exception | rejected
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_type VARCHAR(20) CHECK (document_type IN ('tally_sheet', 'invoice', 'delivery_slip')),
        -- NULL until classification completes
    source VARCHAR(20) NOT NULL CHECK (source IN ('mobile_camera', 'web_upload', 'email', 'batch_upload')),
    s3_bucket VARCHAR(255) NOT NULL,
    s3_key VARCHAR(1024) NOT NULL,
    original_filename VARCHAR(255),
    file_size_bytes BIGINT NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    uploader_user_id UUID REFERENCES users(id),

    -- Image quality assessment
    image_quality_score NUMERIC(3, 2),        -- 0.00-1.00; set by Ingestion Service
    image_quality_details JSONB,              -- {blur_score, resolution, brightness, contrast}
    quality_check_passed BOOLEAN,

    -- Pipeline status tracking
    status VARCHAR(30) NOT NULL DEFAULT 'uploaded'
        CHECK (status IN (
            'uploaded',         -- File in S3, record created, message sent to Ingestion Queue
            'queued',           -- Message received by Ingestion Service
            'quality_check',    -- Image quality assessment in progress
            'rejected',         -- Failed quality check (terminal state — user must re-upload)
            'classifying',      -- Document type classification in progress
            'classified',       -- Type determined, message sent to Processing Queue
            'extracting',       -- Bedrock AI extraction in progress
            'extracted',        -- Extraction complete
            'validating',       -- Deterministic math validation in progress
            'validated',        -- Validation passed
            'matching',         -- 3-way matching in progress (invoices only)
            'completed',        -- Full pipeline complete (matched or stored)
            'exception',        -- Routed to HITL exception queue
            'failed',           -- Unrecoverable error after max retries (DLQ)
            'archived'          -- Moved to archival storage
        )),
    status_message TEXT,                      -- Human-readable status detail for UI display
    status_updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Queue tracking
    ingestion_queue_message_id VARCHAR(255),  -- SQS message ID for traceability
    processing_queue_message_id VARCHAR(255),
    retry_count INTEGER NOT NULL DEFAULT 0,
    max_retries INTEGER NOT NULL DEFAULT 3,
    last_error TEXT,                           -- Last error message if retried

    -- Batch tracking
    batch_id UUID,                            -- Groups documents uploaded in the same batch
    batch_sequence INTEGER,                   -- Order within the batch

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_documents_status ON documents(status);
CREATE INDEX idx_documents_status_updated ON documents(status, status_updated_at);
CREATE INDEX idx_documents_type ON documents(document_type);
CREATE INDEX idx_documents_created ON documents(created_at);
CREATE INDEX idx_documents_batch ON documents(batch_id) WHERE batch_id IS NOT NULL;
CREATE INDEX idx_documents_uploader ON documents(uploader_user_id, created_at DESC);

-- Tally sheet extracted data
CREATE TABLE tally_sheets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id),
    date DATE,
    supplier_id UUID REFERENCES suppliers(id),
    supplier_name_raw VARCHAR(255),
    material_id UUID REFERENCES materials(id),
    material_type_raw VARCHAR(100),
    material_form_raw VARCHAR(100),
    gross_weight_kg NUMERIC(10, 2),
    tare_weight_kg NUMERIC(10, 2),
    net_weight_kg NUMERIC(10, 2),
    vehicle_number VARCHAR(50),
    notes TEXT,
    extraction_confidence JSONB,          -- per-field confidence scores
    validation_status VARCHAR(20) DEFAULT 'pending'
        CHECK (validation_status IN ('pending', 'passed', 'failed', 'overridden')),
    validation_errors JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Invoice extracted data
CREATE TABLE invoices (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id),
    invoice_number VARCHAR(100),
    invoice_date DATE,
    billing_period_start DATE,
    billing_period_end DATE,
    supplier_id UUID REFERENCES suppliers(id),
    supplier_name_raw VARCHAR(255),
    subtotal_jpy NUMERIC(14, 2),
    tax_rate NUMERIC(4, 2),
    tax_amount_jpy NUMERIC(14, 2),
    total_jpy NUMERIC(14, 2),
    extraction_confidence JSONB,
    validation_status VARCHAR(20) DEFAULT 'pending'
        CHECK (validation_status IN ('pending', 'passed', 'failed', 'overridden')),
    validation_errors JSONB,
    match_status VARCHAR(20) DEFAULT 'pending'
        CHECK (match_status IN ('pending', 'full_match', 'partial_match', 'no_match', 'overridden')),
    match_details JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Invoice line items
CREATE TABLE invoice_line_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    invoice_id UUID NOT NULL REFERENCES invoices(id),
    line_number INTEGER NOT NULL,
    material_type_raw VARCHAR(100),
    material_form_raw VARCHAR(100),
    material_id UUID REFERENCES materials(id),
    quantity_kg NUMERIC(10, 2),
    unit_price_jpy NUMERIC(12, 2),
    amount_jpy NUMERIC(14, 2),
    extraction_confidence JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Delivery slip extracted data
CREATE TABLE delivery_slips (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id),
    delivery_slip_number VARCHAR(100),
    delivery_date DATE,
    supplier_id UUID REFERENCES suppliers(id),
    supplier_name_raw VARCHAR(255),
    material_type_raw VARCHAR(100),
    material_form_raw VARCHAR(100),
    material_id UUID REFERENCES materials(id),
    delivered_weight_kg NUMERIC(10, 2),
    notes TEXT,
    extraction_confidence JSONB,
    validation_status VARCHAR(20) DEFAULT 'pending'
        CHECK (validation_status IN ('pending', 'passed', 'failed', 'overridden')),
    validation_errors JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3-way match records
CREATE TABLE match_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    invoice_id UUID NOT NULL REFERENCES invoices(id),
    match_status VARCHAR(20) NOT NULL
        CHECK (match_status IN ('full_match', 'partial_match', 'no_match')),
    total_invoice_weight_kg NUMERIC(10, 2),
    total_tally_weight_kg NUMERIC(10, 2),
    weight_discrepancy_kg NUMERIC(10, 2),
    weight_discrepancy_pct NUMERIC(5, 2),
    price_discrepancies JSONB,
    matched_tally_ids UUID[],
    matched_delivery_slip_ids UUID[],
    reviewed_by UUID REFERENCES users(id),
    reviewed_at TIMESTAMPTZ,
    override_reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Yield tracking
CREATE TABLE yield_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    supplier_id UUID NOT NULL REFERENCES suppliers(id),
    material_id UUID NOT NULL REFERENCES materials(id),
    pre_processing_weight_kg NUMERIC(10, 2) NOT NULL,
    post_processing_weight_kg NUMERIC(10, 2) NOT NULL,
    yield_percentage NUMERIC(5, 2) NOT NULL,
    date DATE NOT NULL,
    is_anomaly BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Users
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    role VARCHAR(30) NOT NULL
        CHECK (role IN ('warehouse_operator', 'back_office_clerk', 'operations_manager', 'administrator')),
    mfa_enabled BOOLEAN DEFAULT FALSE,
    mfa_secret VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    last_login_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Immutable audit log (append-only)
CREATE TABLE audit_logs (
    id BIGSERIAL PRIMARY KEY,
    entity_type VARCHAR(50) NOT NULL,
    entity_id UUID NOT NULL,
    action VARCHAR(30) NOT NULL CHECK (action IN ('create', 'update', 'delete', 'override', 'approve', 'login', 'logout')),
    user_id UUID REFERENCES users(id),
    ip_address INET,
    user_agent TEXT,
    field_name VARCHAR(100),
    old_value TEXT,
    new_value TEXT,
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Audit log is append-only: REVOKE UPDATE, DELETE
-- Applied via migration: REVOKE UPDATE, DELETE ON audit_logs FROM veridian_app;

CREATE INDEX idx_audit_entity ON audit_logs(entity_type, entity_id);
CREATE INDEX idx_audit_user ON audit_logs(user_id);
CREATE INDEX idx_audit_created ON audit_logs(created_at);

-- HITL exception queue
CREATE TABLE exception_queue (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id),
    exception_type VARCHAR(30) NOT NULL
        CHECK (exception_type IN ('low_confidence', 'validation_failure', 'match_failure', 'classification_failure', 'quality_failure')),
    severity VARCHAR(10) NOT NULL CHECK (severity IN ('high', 'medium', 'low')),
    description TEXT NOT NULL,
    details JSONB,
    assigned_to UUID REFERENCES users(id),
    status VARCHAR(20) NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'in_progress', 'resolved', 'dismissed')),
    resolved_by UUID REFERENCES users(id),
    resolved_at TIMESTAMPTZ,
    resolution_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_exception_status ON exception_queue(status);
CREATE INDEX idx_exception_severity ON exception_queue(severity, created_at);
```

### 4.2 S3 Object Structure

```
veridian-raw-documents-{env}/
├── tally_sheets/
│   └── {YYYY}/{MM}/{DD}/{document_id}.{ext}
├── invoices/
│   └── {YYYY}/{MM}/{DD}/{document_id}.{ext}
└── delivery_slips/
    └── {YYYY}/{MM}/{DD}/{document_id}.{ext}

veridian-processed-{env}/
├── extractions/
│   └── {document_id}/
│       ├── extraction_result.json
│       └── validation_report.json
├── match_reports/
│   └── {match_record_id}.json
└── exports/
    └── {export_id}.{csv|pdf}
```

---

## 5. API Design

### 5.1 API Overview

All APIs follow RESTful conventions with JSON request/response bodies. Authentication via JWT Bearer tokens.

**Base URL:** `https://api.veridian.kowa.co.jp/v1`

### 5.2 Core Endpoints

#### Document Upload (Ingestion Entry Points)

| Method | Path | Description | Auth Role |
|---|---|---|---|
| POST | `/documents/upload/presign` | Generate presigned S3 URL + create document record with status `uploaded`. Returns `{document_id, upload_url, expires_in}`. Client uploads directly to S3 via the presigned URL. | All authenticated |
| POST | `/documents/upload/confirm` | Client calls after successful S3 upload to confirm file landed. Triggers SQS Ingestion Queue message. | All authenticated |
| POST | `/documents/upload/direct` | Fallback: multipart/form-data upload for clients that cannot use presigned URLs. Server handles S3 upload + queue dispatch. Max 10 MB per file. | All authenticated |
| POST | `/documents/upload/batch` | Batch presign: accepts array of file metadata, returns array of `{document_id, upload_url}`. Creates batch_id to group documents. Max 20 per batch. | All authenticated |
| GET | `/documents/{id}/status` | Lightweight poll endpoint returning only `{status, status_message, status_updated_at}`. Optimized for frequent polling (cached, ETag support). | All authenticated |
| GET | `/documents/batch/{batch_id}/status` | Batch status: returns status of all documents in a batch. | All authenticated |

#### Document Management

| Method | Path | Description | Auth Role |
|---|---|---|---|
| GET | `/documents` | List documents (paginated, filterable by status, type, date, supplier, batch) | All authenticated |
| GET | `/documents/{id}` | Get document detail with extraction data, validation results, and match status | All authenticated |
| GET | `/documents/{id}/image` | Get pre-signed URL for document image (read-only, 15-min expiry) | All authenticated |
| PATCH | `/documents/{id}/extraction` | Update extracted field values (HITL correction) | Clerk, Manager, Admin |
| POST | `/documents/{id}/reprocess` | Re-submit a failed/rejected document to the Ingestion Queue for reprocessing | Manager, Admin |

#### Tally Sheets

| Method | Path | Description | Auth Role |
|---|---|---|---|
| GET | `/tally-sheets` | List tally sheets (paginated, filterable) | All authenticated |
| GET | `/tally-sheets/{id}` | Get tally sheet detail | All authenticated |
| PATCH | `/tally-sheets/{id}` | Update tally sheet fields | Clerk, Manager, Admin |

#### Invoices

| Method | Path | Description | Auth Role |
|---|---|---|---|
| GET | `/invoices` | List invoices (paginated, filterable) | All authenticated |
| GET | `/invoices/{id}` | Get invoice detail with line items | All authenticated |
| PATCH | `/invoices/{id}` | Update invoice fields | Clerk, Manager, Admin |
| POST | `/invoices/{id}/approve` | Approve matched invoice | Manager, Admin |
| POST | `/invoices/{id}/override` | Override match result with reason | Manager, Admin |

#### Matching

| Method | Path | Description | Auth Role |
|---|---|---|---|
| GET | `/matches` | List match records (paginated) | Clerk, Manager, Admin |
| GET | `/matches/{id}` | Get match detail with linked documents | Clerk, Manager, Admin |
| POST | `/matches/trigger/{invoice_id}` | Manually trigger matching for an invoice | Manager, Admin |

#### Exception Queue

| Method | Path | Description | Auth Role |
|---|---|---|---|
| GET | `/exceptions` | List exceptions (paginated, sorted by priority) | Clerk, Manager, Admin |
| GET | `/exceptions/{id}` | Get exception detail | Clerk, Manager, Admin |
| PATCH | `/exceptions/{id}` | Update exception (assign, resolve, dismiss) | Clerk, Manager, Admin |

#### Dashboard / KPIs

| Method | Path | Description | Auth Role |
|---|---|---|---|
| GET | `/dashboard/kpis` | Get current KPI metrics | Manager, Admin |
| GET | `/dashboard/processing-stats` | Get document processing statistics | Manager, Admin |
| GET | `/dashboard/exception-summary` | Get exception queue summary | Manager, Admin |

#### Auth

| Method | Path | Description | Auth Role |
|---|---|---|---|
| POST | `/auth/login` | Authenticate and receive JWT | Public |
| POST | `/auth/logout` | Invalidate session | All authenticated |
| POST | `/auth/mfa/verify` | Verify MFA token | Public (after login) |
| GET | `/auth/me` | Get current user profile | All authenticated |

#### Audit

| Method | Path | Description | Auth Role |
|---|---|---|---|
| GET | `/audit-logs` | Query audit logs (filterable, paginated) | Manager, Admin |
| GET | `/audit-logs/export` | Export audit logs as CSV/PDF | Admin |

#### Search

| Method | Path | Description | Auth Role |
|---|---|---|---|
| GET | `/search` | Full-text search across documents | All authenticated |

### 5.3 Common API Patterns

#### Pagination
```json
GET /documents?page=1&page_size=20&sort_by=created_at&sort_order=desc

Response:
{
  "data": [...],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total_items": 1523,
    "total_pages": 77
  }
}
```

#### Error Response
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Net weight does not equal gross weight minus tare weight",
    "details": {
      "field": "net_weight_kg",
      "expected": 450.5,
      "actual": 455.0
    }
  }
}
```

#### Filtering
```
GET /documents?document_type=invoice&status=exception&created_after=2026-04-01&supplier_id=abc-123
```

---

## 6. Document Ingestion Pipeline (Detailed Design)

The ingestion pipeline is the critical entry point of VERIDIAN. It must handle uploads from warehouse operators on unreliable mobile connections, back-office clerks via the web dashboard, and automated email ingestion — all without blocking the user or losing a single document. The pipeline uses a **two-stage queue architecture** to decouple fast user-facing operations from slow AI processing.

### 6.1 Why Queues Are Necessary

| Concern | Without Queue | With Queue |
|---|---|---|
| **User experience** | Upload blocks for 15-30s while Bedrock processes | Upload acknowledged in < 2s; processing happens async |
| **Bedrock outage** | Upload fails; user sees error; document may be lost | Upload succeeds; message retries automatically when Bedrock recovers |
| **Burst uploads** | 10 operators uploading simultaneously overwhelm extraction service | SQS absorbs burst; consumers auto-scale to match queue depth |
| **Retry on failure** | Manual re-upload required | Automatic retry with exponential backoff; DLQ catches poison messages |
| **Batch uploads** | 20 files block UI for 5+ minutes | 20 files queued in < 5s; each processed independently |
| **Observability** | Opaque — no visibility into pipeline stage | Document status tracks every stage; real-time updates to UI |

### 6.2 Upload Flow (Web UI / Mobile Camera)

```
┌──────────────────────────────────────────────────────────────────────────┐
│  CLIENT (Web UI / Mobile Browser)                                        │
│                                                                          │
│  1. User captures photo or selects file                                  │
│  2. Client-side pre-validation:                                          │
│     • File type check (JPEG, PNG, PDF only)                              │
│     • File size check (max 10 MB)                                        │
│     • Image resolution check (min 1024×768)                              │
│     • Optional: client-side blur detection (canvas-based)                │
│  3. Call POST /documents/upload/presign                                   │
│     → Receives {document_id, upload_url, expires_in: 300}                │
│  4. PUT file directly to S3 via presigned URL                            │
│     → Upload progress shown to user (XHR/fetch progress events)          │
│  5. Call POST /documents/upload/confirm {document_id}                    │
│     → API verifies file exists in S3, enqueues to SQS Ingestion Queue   │
│     → Returns {status: "queued", document_id}                            │
│  6. UI subscribes to status updates (WebSocket or polling /status)        │
│     → Shows: "Queued" → "Checking quality..." → "Classifying..."         │
│       → "Processing..." → "Complete ✓"                                   │
└──────────────────────────────────────────────────────────────────────────┘
```

#### 6.2.1 Presigned URL Strategy

The client uploads directly to S3 — the file never transits through the API server. This avoids:
- Memory pressure on API containers from large file buffering
- Double bandwidth cost (client→API + API→S3)
- Timeout risk on slow mobile connections

#### 6.2.1a Presign Upload Behavior

| Step | Action | Detail |
|---|---|---|
| 1 | Generate document ID | UUID v4 |
| 2 | Compute S3 key | `incoming/{document_id}/{filename}` |
| 3 | Create document record | Status: `uploaded`, store all metadata (source, s3_bucket, s3_key, filename, file_size, mime_type, uploader_user_id, optional batch_id/batch_sequence) |
| 4 | Generate presigned PUT URL | Bucket: raw documents bucket, Content-Type enforced, Content-Length enforced, Expiry: **300 seconds**, Size condition: 1 byte to 10,485,760 bytes (10 MB) |
| 5 | Return response | `{document_id, upload_url, expires_in: 300}` |

#### 6.2.2 Upload Confirmation & Queue Dispatch

| Step | Action | Detail |
|---|---|---|
| 1 | Verify S3 upload | Call S3 `HeadObject` — if file not found, return 404 error |
| 2 | Anti-tampering check | Compare S3 `ContentLength` against declared `file_size_bytes` — if mismatch, return 400 error |
| 3 | Enqueue to Ingestion Queue | SQS message body: `{document_id, s3_bucket, s3_key, source, uploader_user_id, timestamp}`. Message attribute: `source` (String). Standard queue (not FIFO). |
| 4 | Update document status | Set status to `queued`, status_message to "Queued for quality check and classification", store `ingestion_queue_message_id` |
| 5 | Emit status event | EventBridge event: source `veridian.ingestion`, detail-type `document.status.changed`, detail `{document_id, status: "queued"}` |
| 6 | Return response | `{document_id, status: "queued", status_message}` |

### 6.3 Email Ingestion Flow

```
Supplier Email (invoice@kowa.co.jp)
    │
    ▼
Amazon SES (Inbound)
    │  Rule: store to S3 + trigger Lambda
    ▼
┌────────────────────────────┐
│  Lambda: Email Processor   │
│  1. Parse email (sender,   │
│     subject, date)         │
│  2. Extract attachments    │
│     (PDF, JPEG, PNG)       │
│  3. For each attachment:   │
│     a. Store to S3         │
│     b. Create document     │
│        record in PG        │
│     c. Send SQS message    │
│        to Ingestion Queue  │
│  4. Discard non-document   │
│     attachments            │
└────────────────────────────┘
```

### 6.4 Stage 1: SQS Ingestion Queue → Ingestion Service

The Ingestion Service is a **Lambda function triggered by the SQS Ingestion Queue** (batch size: 1). It performs **image quality assessment** and **document classification** before passing to the processing stage.

#### Ingestion Processing Steps

| Step | Status Set | Action | On Failure |
|---|---|---|---|
| 1 | `quality_check` | Download image from S3. Run image quality assessment (see checks below). Store `image_quality_score`, `image_quality_details`, `quality_check_passed` on document record. | Set status to `rejected`, create exception_queue entry with type `quality_failure`, emit status event. **Stop processing** (message consumed, no retry). |
| 2 | `classifying` | Call Bedrock (Claude) with lightweight classification-only prompt. Temperature: 0.0. | If confidence < 0.80: set status to `exception`, create exception_queue entry with type `classification_failure`, emit status event. **Stop processing.** |
| 3 | `classified` | Set `document_type` on document record. Enqueue message to Processing Queue: `{document_id, document_type, s3_bucket, s3_key}`. Store `processing_queue_message_id`. | SQS visibility timeout expires → automatic retry (up to max 3). |

At each step, the service updates document status in PostgreSQL and emits an EventBridge event (`veridian.ingestion` / `document.status.changed`).

#### Image Quality Assessment Checks

| Check | Threshold | Behavior |
|---|---|---|
| Resolution | Minimum 1024×768 pixels | Reject if below minimum |
| Blur detection | Laplacian variance > 100 | Reject if too blurry (insufficient for OCR) |
| File integrity | Valid JPEG/PNG/PDF structure | Reject if file is corrupt or unsupported format |
| Brightness | Mean pixel value between 50-240 | Reject if too dark or washed out |
| File size | Between 50 KB and 10 MB | Reject if outside range |

#### Document Classification

- Uses Bedrock (Claude) with a lightweight classification-only prompt (not full extraction)
- Temperature: 0.0 for deterministic output
- Classifies into: `tally_sheet`, `invoice`, or `delivery_slip`
- Minimum confidence threshold: **0.80**
- Documents below threshold are routed to HITL exception queue for manual classification

### 6.5 Stage 2: SQS Processing Queue → LangGraph Orchestrator

Once the Ingestion Lambda validates and classifies a document, it enters the Processing Queue. The LangGraph Orchestrator (ECS Fargate, scale-to-zero) consumes from this queue and runs the full extraction → validation → matching pipeline (detailed in Section 7).

### 6.6 Queue Configuration Details

| Parameter | Ingestion Queue | Processing Queue |
|---|---|---|
| **Queue Type** | Standard (order not required) | Standard (order not required) |
| **Visibility Timeout** | 120 seconds (sufficient for QA + classification) | 300 seconds (accounts for Bedrock extraction latency) |
| **Message Retention** | 4 days | 4 days |
| **Max Message Size** | 256 KB (metadata only; files in S3) | 256 KB |
| **Receive Wait Time** | 20 seconds (long polling) | 20 seconds (long polling) |
| **Max Receive Count** | 3 (then DLQ) | 3 (then DLQ) |
| **Delay Seconds** | 0 | 0 |

#### 6.6.1 Dead Letter Queue (DLQ) Handling

Messages that fail processing after 3 attempts are routed to the respective DLQ. A DLQ processor runs on a schedule (every 5 minutes) to:

1. Read DLQ messages (non-destructive peek).
2. Update the corresponding document record: `status = "failed"`, `last_error = <error details>`.
3. Emit EventBridge event for notification service (alerts Operations Manager).
4. Optionally: create an exception queue entry for manual investigation.

**DLQ Processor** (Lambda, triggered by CloudWatch Events every 5 minutes):

| Step | Action |
|---|---|
| 1 | Read up to 10 messages from DLQ (non-destructive peek) |
| 2 | For each message: update document record — set `status = "failed"`, `status_message = "Processing failed after maximum retries"`, `last_error` from message attributes |
| 3 | Emit EventBridge event: source `veridian.dlq`, detail-type `document.processing.failed`, detail `{document_id, retry_count, last_error}` |
| 4 | Optionally create exception_queue entry for manual investigation |
| 5 | Delete processed message from DLQ |

#### 6.6.2 Retry Strategy

| Attempt | Delay | Behavior |
|---|---|---|
| 1st | Immediate | Normal processing attempt |
| 2nd | ~30s (visibility timeout release) | Automatic retry by SQS; document `retry_count` incremented |
| 3rd | ~30s | Final attempt; if fails, message moves to DLQ |
| DLQ | N/A | Document marked as `failed`; Operations Manager alerted; manual reprocess available via `POST /documents/{id}/reprocess` |

### 6.7 Real-Time Status Updates

The dashboard and mobile UI receive real-time document status updates through two complementary mechanisms:

#### Option A: WebSocket (Primary — for connected clients)

```
Client ←──WebSocket──→ API Gateway WebSocket API
                              │
                              ▼
                       Lambda: OnConnect
                       (stores connection_id + user_id in DynamoDB)
                              │
EventBridge ──────────────────┘
"document.status.changed"     │
                              ▼
                       Lambda: BroadcastStatus
                       (sends status update to all connections
                        belonging to the document's uploader)
```

#### Option B: Polling (Fallback — for unreliable connections)

```
Client polls: GET /documents/{id}/status
  → Response (with ETag for conditional requests):
    {
      "document_id": "abc-123",
      "status": "extracting",
      "status_message": "AI extraction in progress...",
      "status_updated_at": "2026-04-04T10:32:15Z",
      "progress": {
        "stage": 3,
        "total_stages": 5,
        "stage_name": "AI Extraction"
      }
    }

Recommended poll interval: 3 seconds while status is active;
stop polling when status is terminal (completed, rejected, failed).
```

### 6.8 Batch Upload Handling

When a user uploads multiple documents (e.g., a stack of tally sheets photographed in sequence):

1. Client calls `POST /documents/upload/batch` with an array of file metadata.
2. API creates a `batch_id` (UUID) and returns presigned URLs for each file.
3. Client uploads files in parallel to S3.
4. Client calls `POST /documents/upload/confirm` for each file (can be parallelized).
5. Each document enters the Ingestion Queue independently.
6. Client polls `GET /documents/batch/{batch_id}/status` for aggregate progress.

```json
// POST /documents/upload/batch request
{
  "files": [
    {"filename": "tally_001.jpg", "content_type": "image/jpeg", "file_size": 2340000},
    {"filename": "tally_002.jpg", "content_type": "image/jpeg", "file_size": 1890000},
    {"filename": "tally_003.jpg", "content_type": "image/jpeg", "file_size": 2100000}
  ],
  "source": "mobile_camera"
}

// Response
{
  "batch_id": "batch-uuid-here",
  "documents": [
    {"document_id": "doc-1", "upload_url": "https://s3...presigned...", "sequence": 1},
    {"document_id": "doc-2", "upload_url": "https://s3...presigned...", "sequence": 2},
    {"document_id": "doc-3", "upload_url": "https://s3...presigned...", "sequence": 3}
  ],
  "expires_in": 300
}

// GET /documents/batch/{batch_id}/status response
{
  "batch_id": "batch-uuid-here",
  "total": 3,
  "by_status": {
    "completed": 1,
    "extracting": 1,
    "queued": 1
  },
  "documents": [
    {"document_id": "doc-1", "status": "completed", "document_type": "tally_sheet"},
    {"document_id": "doc-2", "status": "extracting", "document_type": "tally_sheet"},
    {"document_id": "doc-3", "status": "queued", "document_type": null}
  ]
}
```

### 6.9 Ingestion Pipeline Monitoring

| Metric | Alarm | Action |
|---|---|---|
| Ingestion Queue depth | > 50 messages for > 5 minutes | Lambda concurrency auto-scales; alert if sustained |
| Processing Queue depth | > 30 messages for > 5 minutes | Auto-scale LangGraph Orchestrator tasks (0 → 4) |
| Ingestion Queue age of oldest message | > 10 minutes | SNS alert to ops team |
| Processing Queue age of oldest message | > 30 minutes | SNS alert to ops team |
| Ingestion DLQ depth | > 0 | Immediate SNS alert |
| Processing DLQ depth | > 0 | Immediate SNS alert |
| Document stuck in non-terminal status | > 15 minutes without status change | CloudWatch Events rule triggers status check Lambda |
| Upload confirmation rate | < 90% of presigned URLs confirmed within 5 min | Alert: possible client-side upload failures |

---

## 7. LangGraph Orchestration Pipeline

### 7.1 Pipeline Graph

```
                    ┌─────────────┐
                    │   START     │
                    │  (SQS msg)  │
                    └──────┬──────┘
                           ▼
                    ┌─────────────┐
                    │  Classify   │ ── classification_failure ──▶ HITL Queue
                    │  Document   │
                    └──────┬──────┘
                           ▼
                    ┌─────────────┐
                    │   Extract   │ ── extraction_failure ──▶ Retry (max 3)
                    │   (Bedrock) │                              └──▶ HITL Queue
                    └──────┬──────┘
                           ▼
                    ┌─────────────┐
                    │  Confidence │ ── any field < 0.7 ──▶ HITL Queue
                    │   Check     │                        (await correction)
                    └──────┬──────┘                             │
                           │◀───────────────────────────────────┘
                           ▼
                    ┌─────────────┐
                    │  Validate   │ ── math errors ──▶ HITL Queue
                    │  (Math)     │                    (await correction)
                    └──────┬──────┘                         │
                           │◀───────────────────────────────┘
                           ▼
                    ┌─────────────┐
                    │  Store      │
                    │  Results    │
                    └──────┬──────┘
                           ▼
                    ┌─────────────────┐
                    │ Is Invoice?     │──── No ──▶ END (tally/slip stored)
                    └──────┬──────────┘
                           │ Yes
                           ▼
                    ┌─────────────┐
                    │  3-Way      │
                    │  Match      │
                    └──────┬──────┘
                      ┌────┼────┐
                      ▼    ▼    ▼
                   FULL  PART  NO
                   MATCH MATCH MATCH
                      │    │    │
                      ▼    ▼    ▼
                   Auto  HITL  HITL
                   Approve Queue Queue
                      │    │    │
                      └────┴────┘
                           ▼
                         END
```

### 7.2 LangGraph State Schema

The orchestrator maintains the following state fields, checkpointed to PostgreSQL at each node transition:

| Group | Field | Type | Description |
|---|---|---|---|
| **Input** | `document_id` | string (UUID) | Document being processed |
| | `s3_bucket` | string | S3 bucket containing the document |
| | `s3_key` | string | S3 object key |
| **Classification** | `document_type` | `"tally_sheet"` \| `"invoice"` \| `"delivery_slip"` \| null | Determined by Ingestion Service |
| | `classification_confidence` | float (0.0-1.0) \| null | Classification confidence score |
| **Extraction** | `extraction_result` | object \| null | Structured JSON per document type schema (see Section 7 of PRD) |
| | `extraction_confidence` | object \| null | Per-field confidence scores `{field_name: float}` |
| | `extraction_attempts` | integer | Number of Bedrock extraction attempts (max 3) |
| **Validation** | `validation_passed` | boolean \| null | Whether all deterministic checks passed |
| | `validation_errors` | array \| null | List of `{rule_id, description, expected, actual}` |
| **Matching** | `match_status` | `"full_match"` \| `"partial_match"` \| `"no_match"` \| null | Invoices only |
| | `match_details` | object \| null | Weight comparison, price comparison, matched IDs |
| **HITL** | `requires_hitl` | boolean | Whether human review is needed |
| | `hitl_reason` | string \| null | Why HITL was triggered |
| | `hitl_resolved` | boolean | Whether human has completed review |
| **Pipeline** | `pipeline_status` | `"running"` \| `"awaiting_hitl"` \| `"completed"` \| `"failed"` | Current pipeline state |
| | `error` | string \| null | Error message if pipeline failed |

### 7.3 HITL Pause/Resume Mechanism

The LangGraph orchestrator uses **PostgreSQL-backed checkpointing** to persist state when awaiting HITL review:

1. Pipeline reaches a HITL node → state is checkpointed to PostgreSQL.
2. Exception is created in `exception_queue` with the `document_id` and checkpoint reference.
3. Human reviews and corrects data via the dashboard API (`PATCH /documents/{id}/extraction`).
4. Dashboard calls `POST /pipeline/resume/{document_id}` → orchestrator reloads checkpoint and continues from the HITL node.

---

## 8. AI Extraction Design

### 8.1 Bedrock Integration

| Parameter | Value |
|---|---|
| **Model** | Claude Sonnet (latest available on Bedrock) |
| **Region** | ap-northeast-1 (Tokyo) |
| **Data Retention** | Zero Data Retention policy enabled |
| **Max Tokens** | 4096 per extraction call |
| **Temperature** | 0.0 (deterministic extraction) |
| **Retry Policy** | 3 attempts with exponential backoff (1s, 2s, 4s) |
| **Timeout** | 30 seconds per call |

### 8.2 Prompt Engineering Strategy

Each document type has a dedicated system prompt + structured output schema. Prompts are stored as versioned templates alongside application code.

#### Prompt Rules (applied to all document types)

| Rule # | Instruction |
|---|---|
| 1 | Extract ALL visible fields. If a field is not visible or illegible, set it to null. |
| 2 | For each extracted field, provide a confidence score (0.0-1.0). |
| 3 | Map material forms to canonical values: カタマリ, ダンゴ, 粉砕, ペレット. |
| 4 | Weights must be in kilograms (kg). Convert if the document uses other units. |
| 5 | Dates must be in YYYY-MM-DD format. Handle Japanese date formats (令和/平成). |
| 6 | Return ONLY valid JSON matching the provided schema. No commentary. |

Each prompt identifies the AI as "a document extraction specialist for a Japanese plastic trading company" and specifies the document type being processed (入庫票, 請求書, or 納品書). The output JSON schema matches the document type schemas defined in PRD Section 7.

### 8.3 Confidence Scoring

| Confidence Range | Label | Action |
|---|---|---|
| 0.9 - 1.0 | High | Auto-accept |
| 0.7 - 0.89 | Medium | Accept with visual highlight (yellow) |
| 0.0 - 0.69 | Low | Route to HITL queue (red highlight) |

---

## 9. Validation Engine

### 9.1 Validation Rules (Deterministic — No AI)

#### Tally Sheet Validation Rules

| Rule ID | Description | Check Logic | Tolerance |
|---|---|---|---|
| TS-001 | Net weight must equal gross weight minus tare weight | `net_weight_kg == gross_weight_kg - tare_weight_kg` | ±0.5 kg |
| TS-002 | All weights must be positive | `gross_weight_kg > 0 AND tare_weight_kg >= 0 AND net_weight_kg > 0` | None |
| TS-003 | Gross weight must be greater than tare weight | `gross_weight_kg > tare_weight_kg` | None |

#### Invoice Validation Rules

| Rule ID | Description | Check Logic | Tolerance |
|---|---|---|---|
| INV-001 | Sum of line item amounts must equal subtotal | `SUM(line_items.amount_jpy) == subtotal_jpy` | ±1 JPY |
| INV-002 | Each line item amount must equal quantity × unit price | `line_item.amount_jpy == line_item.quantity_kg × line_item.unit_price_jpy` | ±1 JPY |
| INV-003 | Tax amount must equal subtotal × tax rate | `tax_amount_jpy == subtotal_jpy × tax_rate` | ±1 JPY |
| INV-004 | Total must equal subtotal + tax amount | `total_jpy == subtotal_jpy + tax_amount_jpy` | ±1 JPY |

Each validation rule is a deterministic function with a `rule_id`, `description`, and `tolerance`. The validation engine runs all applicable rules for the document type and returns a result containing: pass/fail status, list of specific check failures with expected vs actual values.

---

## 10. 3-Way Matching Algorithm

### 10.1 Matching Logic

#### Matching Steps

| Step | Action | Detail |
|---|---|---|
| 1 | Retrieve invoice | Load invoice record and all associated line items |
| 2 | Find matching tally sheets | Query by: same supplier, date within invoice billing period (±3 days tolerance), same material type |
| 3 | Find matching delivery slips | Query by: same criteria as tally sheets |
| 4a | Compare weights | Invoice total weight vs SUM(matched tally sheet net weights). Tolerance: **±1%** |
| 4b | Compare prices | Invoice unit prices vs master price list. Tolerance: **±0 JPY (exact match required)** |
| 5 | Determine match status | Apply match status rules (see Section 10.2) |

#### Match Result Structure

| Field | Type | Description |
|---|---|---|
| `status` | `"full_match"` \| `"partial_match"` \| `"no_match"` | Overall match determination |
| `weight_comparison.invoice_total_kg` | float | Total weight from invoice |
| `weight_comparison.tally_total_kg` | float | Sum of matched tally sheet net weights |
| `weight_comparison.discrepancy_kg` | float | Absolute weight difference |
| `weight_comparison.discrepancy_pct` | float | Percentage weight difference |
| `weight_comparison.within_tolerance` | boolean | Whether within ±1% tolerance |
| `price_comparison.line_items[]` | array | Per-line price check results |
| `price_comparison.line_items[].material_type` | string | Material being compared |
| `price_comparison.line_items[].invoice_unit_price` | float | Price on invoice |
| `price_comparison.line_items[].master_unit_price` | float | Price from master price list |
| `price_comparison.line_items[].matches` | boolean | Whether prices match exactly |
| `matched_tally_sheet_ids` | array of UUID | Tally sheets used in match |
| `matched_delivery_slip_ids` | array of UUID | Delivery slips used in match |
| `discrepancies` | array | Detailed discrepancy descriptions |

### 10.2 Match Status Rules

| Condition | Status |
|---|---|
| Weight within tolerance AND all prices match | `full_match` |
| Weight within tolerance BUT price discrepancy found | `partial_match` |
| Weight exceeds tolerance (regardless of price) | `partial_match` |
| No matching tally sheets found for invoice period | `no_match` |

---

## 11. Frontend Architecture

### 11.1 Technology Stack

| Layer | Technology |
|---|---|
| **Framework** | Next.js 14 (App Router) |
| **Language** | TypeScript |
| **UI Library** | React 18 |
| **Component Library** | shadcn/ui + Tailwind CSS |
| **State Management** | TanStack Query (server state) + Zustand (client state) |
| **Internationalization** | next-intl (Japanese/English) |
| **Charts** | Recharts |
| **Authentication** | JWT with HTTP-only cookies |
| **Deployment** | Static export → S3 + CloudFront (serverless, pay-per-request) |

### 11.2 Page Structure

```
/login                          # Authentication
/dashboard                      # KPI overview + exception summary
/documents                      # Document list with filters
/documents/[id]                 # Document detail (side-by-side view)
/documents/upload               # Upload interface (camera + file)
/invoices                       # Invoice list with match status
/invoices/[id]                  # Invoice detail + 3-way match view
/exceptions                     # Exception queue (prioritized)
/exceptions/[id]                # Exception review + correction
/reports                        # Yield reports, audit exports
/settings                       # User management, system config
```

### 11.3 Mobile Capture Interface

The warehouse operator interface is optimized for mobile use:
- Full-screen camera capture with auto-focus
- Image quality preview with accept/retake options
- Minimal UI — large buttons, high contrast
- Offline queue with sync when connectivity restored (stretch goal)

---

## 12. Security Architecture

### 12.1 Authentication & Authorization

| Mechanism | Implementation |
|---|---|
| Authentication | JWT (RS256) with 15-minute access token + 7-day refresh token |
| MFA | TOTP (Time-based One-Time Password) via authenticator app; mandatory for Manager/Admin |
| Password policy | Minimum 12 characters, complexity requirements, bcrypt hashing (cost factor 12) |
| Session management | HTTP-only secure cookies; 30-minute inactivity timeout |
| RBAC enforcement | Middleware-level role check on every API endpoint |

### 12.2 RBAC Permission Matrix

| Permission | Warehouse Operator | Back-Office Clerk | Operations Manager | Administrator |
|---|---|---|---|---|
| Upload documents | Yes | Yes | Yes | Yes |
| View documents | Own uploads only | All | All | All |
| Edit extracted data | No | Yes | Yes | Yes |
| View exception queue | No | Yes | Yes | Yes |
| Resolve exceptions | No | Yes | Yes | Yes |
| Approve invoices | No | No | Yes | Yes |
| Override match results | No | No | Yes | Yes |
| View KPI dashboard | No | No | Yes | Yes |
| View audit logs | No | No | Yes | Yes |
| Export audit logs | No | No | No | Yes |
| Manage users | No | No | No | Yes |
| System configuration | No | No | No | Yes |

### 12.3 Data Protection

- **At rest:** AES-256 encryption (S3 SSE-S3, RDS encryption, EBS encryption)
- **In transit:** TLS 1.2+ enforced on all endpoints
- **Secrets:** AWS Secrets Manager with automatic rotation for DB credentials
- **Audit log integrity:** PostgreSQL `REVOKE UPDATE, DELETE` on audit_logs table; additional CloudWatch log export for tamper evidence
- **VPC isolation:** All services in private subnets; VPC endpoints for S3, Bedrock, SQS, Secrets Manager

---

## 13. CI/CD Pipeline

### 13.1 Pipeline Overview

```
GitHub Repository
    │
    ▼
┌──────────────────────┐
│  GitHub Actions       │
│  (CI Pipeline)        │
├──────────────────────┤
│  1. Lint (ruff)       │
│  2. Type check (mypy) │
│  3. Unit tests        │
│     (pytest)          │
│  4. Integration tests │
│  5. Security scan     │
│     (bandit)          │
│  6. Build Docker      │
│     image (shared)    │
│  7. Push to ECR       │
│  8. Deploy Lambdas    │
│     (update image)    │
│  9. Deploy ECS        │
│     Orchestrator      │
│     (update task def) │
│ 10. Deploy to staging │
└────────┬─────────────┘
         ▼
┌──────────────────────┐
│  Staging Env          │
│  (Auto-deploy)        │
├──────────────────────┤
│  Smoke tests          │
│  E2E tests            │
└────────┬─────────────┘
         ▼ (Manual approval)
┌──────────────────────┐
│  Production Env       │
│  (Blue/Green for ECS, │
│   alias swap for      │
│   Lambda)             │
└──────────────────────┘
```

### 13.2 Infrastructure as Code

| Tool | Usage |
|---|---|
| **Terraform** | All AWS infrastructure provisioning |
| **Docker** | Service containerization |
| **GitHub Actions** | CI/CD orchestration |

### 13.3 Environment Strategy

| Environment | Purpose | Deployment |
|---|---|---|
| `dev` | Local development + shared dev services | Manual / on-demand |
| `staging` | Pre-production validation | Auto-deploy on merge to `main` |
| `production` | Live system | Manual approval + blue/green deployment |

---

## 14. Observability & Monitoring

### 14.1 Logging

| Aspect | Implementation |
|---|---|
| Format | Structured JSON (timestamp, level, service, trace_id, message, context) |
| Destination | CloudWatch Logs (per service log group) |
| Retention | 90 days in CloudWatch; archived to S3 for 7 years |
| Sensitive data | PII and financial data masked in logs |

### 14.2 Metrics & Alarms

| Metric | Alarm Threshold | Action |
|---|---|---|
| API error rate (5xx) | > 5% over 5 minutes | SNS notification to ops team |
| Extraction latency P95 | > 15 seconds | SNS notification |
| SQS queue depth | > 100 messages for > 10 minutes | Auto-scale ECS tasks + notification |
| RDS CPU utilization | > 80% for 10 minutes | SNS notification |
| Failed login attempts | > 10 from same IP in 5 minutes | WAF block + notification |
| DLQ message count | > 0 | Immediate notification |

### 14.3 Tracing

- **AWS X-Ray** integrated across all services
- Each document processing request gets a unique trace ID propagated through SQS, ECS, and Bedrock calls
- Trace data retained for 30 days

---

## 15. Disaster Recovery & Backup

| Component | Strategy | RPO | RTO |
|---|---|---|---|
| **Aurora Serverless v2 PostgreSQL** | Automated daily snapshots + continuous WAL archiving; Multi-AZ failover | < 1 hour | < 15 min (failover) |
| **S3 Documents** | S3 Standard with versioning enabled; cross-region replication optional | 0 (real-time) | 0 |
| **Lambda Functions** | Stateless; automatic retry; no recovery needed | N/A | N/A |
| **ECS Orchestrator** | Stateless (state in PostgreSQL); auto-restart on failure; scale-to-zero when idle | N/A | < 5 min |
| **Secrets Manager** | Managed by AWS; replicated within region | N/A | N/A |
| **LangGraph State** | PostgreSQL-backed; covered by RDS backup | < 1 hour | < 15 min |

---

## 16. Development Standards

### 16.1 Code Standards

| Aspect | Standard |
|---|---|
| **Language** | Python 3.12+ (backend), TypeScript 5.x (frontend) |
| **Linting** | ruff (Python), ESLint + Prettier (TypeScript) |
| **Type Checking** | mypy --strict (Python), TypeScript strict mode |
| **Testing** | pytest (unit + integration), Playwright (E2E) |
| **Coverage** | Minimum 80% line coverage for core services |
| **API Documentation** | Auto-generated OpenAPI 3.1 via FastAPI |

### 16.2 Git Workflow

| Aspect | Convention |
|---|---|
| **Branching** | `main` (production), `develop` (integration), `feature/*`, `fix/*`, `hotfix/*` |
| **Commit messages** | Conventional Commits (feat:, fix:, docs:, chore:, refactor:, test:) |
| **Pull requests** | Required review from 1 team member; CI must pass |
| **Versioning** | Semantic Versioning (MAJOR.MINOR.PATCH) |

### 16.3 Project Structure

```
VERIDIAN/
├── CLAUDE.md                    # AI assistant context
├── PRD.md                       # Product requirements
├── TDD.md                       # Technical design (this document)
├── infrastructure/
│   └── terraform/               # IaC definitions
│       ├── environments/
│       │   ├── dev/
│       │   ├── staging/
│       │   └── production/
│       └── modules/
│           ├── vpc/
│           ├── aurora/          # Aurora Serverless v2
│           ├── s3/
│           ├── sqs/
│           ├── lambda/          # Lambda functions (API, Ingestion, DLQ)
│           ├── api-gateway/     # API Gateway HTTP API
│           ├── ecs/             # ECS Fargate (Orchestrator only)
│           ├── ecr/
│           ├── eventbridge/
│           ├── waf/
│           ├── secrets/
│           ├── monitoring/
│           └── cloudfront/      # Frontend CDN
├── backend/
│   ├── pyproject.toml
│   ├── Dockerfile               # Shared base image for Lambda + ECS
│   ├── src/
│   │   └── veridian/
│   │       ├── __init__.py
│   │       ├── main.py              # FastAPI application entry
│   │       ├── config.py            # Settings & environment config
│   │       ├── handlers/            # Lambda entry points
│   │       │   ├── api.py           # Mangum adapter for FastAPI
│   │       │   ├── ingestion.py     # SQS trigger handler
│   │       │   └── dlq_processor.py # DLQ processing handler
│   │       ├── models/              # SQLAlchemy ORM models
│   │       │   ├── document.py
│   │       │   ├── tally_sheet.py
│   │       │   ├── invoice.py
│   │       │   ├── delivery_slip.py
│   │       │   ├── match_record.py
│   │       │   ├── user.py
│   │       │   └── audit_log.py
│   │       ├── schemas/             # Pydantic request/response schemas
│   │       ├── api/                 # FastAPI route handlers
│   │       │   ├── documents.py
│   │       │   ├── invoices.py
│   │       │   ├── exceptions.py
│   │       │   ├── dashboard.py
│   │       │   ├── auth.py
│   │       │   └── audit.py
│   │       ├── services/            # Business logic layer
│   │       │   ├── ingestion.py
│   │       │   ├── extraction.py
│   │       │   ├── validation.py
│   │       │   ├── matching.py
│   │       │   └── yield_logic.py
│   │       ├── orchestrator/        # LangGraph pipeline
│   │       │   ├── graph.py
│   │       │   ├── nodes.py
│   │       │   └── state.py
│   │       ├── core/                # Shared utilities
│   │       │   ├── auth.py
│   │       │   ├── database.py
│   │       │   ├── logging.py
│   │       │   └── exceptions.py
│   │       └── prompts/             # Bedrock prompt templates
│   │           ├── tally_sheet.py
│   │           ├── invoice.py
│   │           └── delivery_slip.py
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── fixtures/
│   ├── migrations/                  # Alembic database migrations
│   │   └── versions/
│   └── workers/
│       └── orchestrator.py          # ECS Fargate entrypoint (SQS consumer)
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   ├── next.config.js
│   ├── src/
│   │   ├── app/                     # Next.js App Router pages
│   │   ├── components/              # React components
│   │   ├── lib/                     # Utilities, API client
│   │   ├── hooks/                   # Custom React hooks
│   │   └── i18n/                    # Internationalization files
│   └── public/
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── deploy.yml
└── docker-compose.yml               # Local development environment
```

> **Note on Lambda packaging:** All Lambda functions use **container images** (not ZIP packages) built from the shared `backend/Dockerfile`. This ensures dependency consistency between Lambda functions and the ECS orchestrator. The `handlers/` directory contains Lambda-specific entry points, while all business logic lives in `services/`, `models/`, and `core/`.

---

## 17. Technical Requirements Summary

### TR-1: Infrastructure

| ID | Requirement |
|---|---|
| TR-1.1 | All infrastructure defined as Terraform modules; no manual console provisioning |
| TR-1.2 | Multi-AZ deployment for Aurora Serverless v2 and ECS Fargate orchestrator |
| TR-1.3 | VPC endpoints for S3, Bedrock, SQS, Secrets Manager (no public internet traffic for service-to-service) |
| TR-1.4 | Container images scanned for vulnerabilities before deployment (ECR image scanning) |
| TR-1.5 | Blue/green deployment for ECS orchestrator; Lambda alias swap for serverless functions |
| TR-1.6 | Serverless-first: Lambda for event-driven workloads; ECS Fargate (scale-to-zero) only for LangGraph orchestrator |

### TR-2: Backend

| ID | Requirement |
|---|---|
| TR-2.1 | All services built with FastAPI; auto-generated OpenAPI documentation |
| TR-2.2 | SQLAlchemy 2.0 ORM with Alembic for database migrations |
| TR-2.3 | Pydantic v2 for all request/response validation |
| TR-2.4 | Structured logging with correlation IDs across all services |
| TR-2.5 | Health check endpoint (`/health`) on API service returning status + dependency checks; ECS orchestrator uses container health check |
| TR-2.6 | Graceful shutdown handling for ECS orchestrator task termination signals (SIGTERM); Lambda functions are stateless and require no shutdown handling |
| TR-2.7 | Lambda functions use **container images** from shared Dockerfile for dependency consistency with ECS orchestrator |
| TR-2.8 | FastAPI runs on Lambda via **Mangum** adapter (ASGI-to-Lambda bridge) |

### TR-3: AI/ML

| ID | Requirement |
|---|---|
| TR-3.1 | All Bedrock calls routed through a single abstraction layer for prompt versioning and metrics |
| TR-3.2 | Prompt templates stored in code (not hardcoded strings); versioned alongside application code |
| TR-3.3 | Extraction results cached in PostgreSQL to avoid redundant Bedrock calls on retry |
| TR-3.4 | Confidence scoring calibrated against labeled test dataset (minimum 200 documents) |

### TR-4: Frontend

| ID | Requirement |
|---|---|
| TR-4.1 | Server-side rendering for initial page load; client-side navigation thereafter |
| TR-4.2 | Optimistic UI updates for HITL corrections with rollback on API failure |
| TR-4.3 | Image viewer with zoom, pan, and rotate for document review |
| TR-4.4 | Real-time updates via WebSocket or SSE for exception queue changes |
| TR-4.5 | Responsive design: desktop-first for dashboard, mobile-first for capture interface |

### TR-5: Testing

| ID | Requirement |
|---|---|
| TR-5.1 | Unit tests for all validation rules and matching logic (100% coverage on these modules) |
| TR-5.2 | Integration tests for database operations and API endpoints |
| TR-5.3 | E2E tests for critical user flows: upload → extract → validate → match → approve |
| TR-5.4 | Load testing: system must handle 500 documents/day with P95 latency within NFR thresholds |
| TR-5.5 | Extraction accuracy benchmarked against labeled test set before each production deployment |
