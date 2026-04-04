# CLAUDE.md - Project VERIDIAN

> **IMPORTANT:** For all queries, implementation decisions, and code generation, you MUST also refer to:
> - **[PRD.md](./PRD.md)** — Comprehensive Product Requirements Document containing all Functional Requirements (FR-1 through FR-8), Non-Functional Requirements (NFR-1 through NFR-7), user personas, document schemas, acceptance criteria, and success metrics.
> - **[TDD.md](./TDD.md)** — Comprehensive Technical Design Document containing system architecture, service design, database schema, API specifications, LangGraph pipeline design, AI extraction strategy, validation rules, 3-way matching algorithm, frontend architecture, security model, CI/CD pipeline, and all Technical Requirements (TR-1 through TR-5).
>
> These documents are the **source of truth** for all product and technical decisions. Any code written must conform to the specifications defined in PRD.md and TDD.md.

## Project Overview

**Project VERIDIAN** (Veritas & Viridian) is an enterprise-grade AI Digital Transformation (DX) initiative for **Kowa Tsusho** (広和通商), a Japanese trading company. It automates a manual, paper-based supply chain and procurement workflow using an AWS-based Agentic AI solution.

- **Goal:** 90% reduction in document processing time, 100% elimination of manual transcription errors.
- **Context:** Aligned with Japan's 2026 Digitalization/AI Introduction Subsidy and SME Labor-Saving Investment Subsidy.
- **Architecture Lead:** David B - Senior AI Solution Architect / CTO
- **Project Owner:** Mr. Lee - CEO of Kowa

## Problem Being Solved

Warehouse staff record weights on paper tally sheets (入庫票) -> 24-48hr delay -> manual Excel transcription (15-20 hrs/week) -> errors found only at month-end -> 45 min per invoice reconciliation. VERIDIAN replaces this with digital ingestion, AI extraction, automated validation, and 3-way matching.

## Core Workflow

1. **Digital Ingestion** - Mobile photos of tally sheets (S3) + email invoice attachments
2. **AI Vision Extraction** - AWS Bedrock (Claude) extracts structured JSON from handwritten Japanese
3. **Agentic Validation** - Python agent verifies math integrity (line items == total)
4. **Automated 3-Way Matching** - Cross-reference invoice weight vs delivery weight in DB
5. **Exception Management** - Humans only alerted on discrepancies (HITL)

## Tech Stack

- **Cloud:** AWS (Tokyo Region) — **Serverless-first architecture** for budget optimization
- **AI Engine:** Amazon Bedrock (Claude Sonnet)
- **API Layer:** AWS Lambda (FastAPI + Mangum) behind API Gateway HTTP API
- **Ingestion:** AWS Lambda triggered by SQS
- **Orchestration:** LangGraph (deployed on AWS ECS Fargate, **scale-to-zero**)
- **Database:** Amazon Aurora Serverless v2 PostgreSQL (with pgvector)
- **Backend:** Python microservices with FastAPI
- **Frontend:** Next.js static export on S3 + CloudFront
- **Hardware:** Rugged industrial tablets, IoT Bluetooth scales

## Key Document Types

- 納品書 (Delivery Slips)
- 請求書 (Invoices)
- 入庫票 (Warehouse Tally Sheets)

## Domain-Specific Terms

- カタマリ, ダンゴ, 粉砕 - Trade-specific jargon for plastic material forms
- HDPE, ABS - Raw plastic material types
- 国内取引進行表 - Domestic trade progress ledger (the Excel master ledger being replaced)
- Yield Logic - Percentage of weight loss between pre/post-processing stages

## Non-Functional Requirements

- **Performance:** < 15 seconds per page for extraction + validation
- **Data Sovereignty:** Amazon Bedrock Zero Data Retention; no Kowa data used for model training
- **Security:** AES-256 at rest, TLS 1.2+ in transit, SECURITY ACTION (★) compliance
- **Auditability:** Immutable history of all data modifications (Japanese Electronic Record Keeping Law)
- **Reliability:** AWS Step Functions for state management during HITL approval pauses

## Success Metrics

- 85% reduction in back-office document processing hours
- 0% payment discrepancies
- Invoice matching: 45 min -> under 2 min
- Enable 3.5% average annual wage increase for staff

## Implementation Phases

1. **Phase 1 (Month 1):** Subsidy application, Security Action cert, environment provisioning
2. **Phase 2 (Month 2-4):** Core development (Agentic Loops + Math Validation)
3. **Phase 3 (Month 5-7):** Hardware deployment + pilot testing at primary warehouse
4. **Phase 4 (Month 8):** Full rollout, staff training, subsidy reporting

## Out of Scope (Phase 1)

- International export documents (Commercial Invoices, Bill of Lading)
- Automated outbound Sales Invoice generation
- Direct API integration with legacy Japanese accounting software

## Commands

```bash
# TBD - add dev commands as project scaffolding is built
```

## Conventions

- Python-based microservices
- FastAPI for API endpoints
- Japanese document types and trade terminology must be handled correctly
- All data modifications must be auditable (user ID, timestamp, old vs new value)


## Rules
- No source code should be in TDD.MD and PRD.MD
