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
2. **AI Vision Extraction** - Multi-model provider chain (OpenAI/Anthropic/OpenRouter/localhost) extracts structured JSON from handwritten Japanese
3. **Agentic Validation** - Python agent verifies math integrity (line items == total)
4. **Automated 3-Way Matching** - Cross-reference invoice weight vs delivery weight in DB
5. **Exception Management** - Humans only alerted on discrepancies (HITL)

## Tech Stack

- **Cloud:** AWS (Tokyo Region) — **Serverless-first architecture** for budget optimization
- **AI Engine:** Multi-model provider chain — OpenAI GPT-4o (primary), Anthropic Claude (fallback), OpenRouter (fallback), Ollama Gemma 4 localhost (fallback)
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
- **Data Sovereignty:** Zero Data Retention enforced per AI provider; no Kowa data used for model training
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

---

> **TOP PRIORITY — MANDATORY: Follow Harness Engineering Principles When Building Agents**
>
> All agentic AI development in VERIDIAN **MUST** follow the **Harness Engineering** discipline. The model generates responses; the **harness handles everything else** — reliability, cost control, safety, and production-readiness. Failing to apply these principles is a blocking issue.
>
> ### What is Harness Engineering?
>
> Harness Engineering is the practice of building the deterministic infrastructure that wraps around AI agents to make them reliable in production. An **agent harness** manages long-running tasks, enforces constraints, and provides observability — the model is just one component inside the harness.
>
> ### Core Principles to Follow
>
> 1. **Architectural Constraints** — Enforce module boundaries, stable data structures, and domain-specific rules via machine-readable artifacts (schema validators, architecture decision records, typed contracts). Never let the agent operate without guardrails.
> 2. **Feedback Loops & Observability** — Build closed-loop systems: trace failures, cluster error patterns, and feed corrections back into the harness. Every agent action must be observable and auditable.
> 3. **Documentation as Context** — Maintain structured docs (CLAUDE.md, PRD.md, TDD.md) as the system of record. These are injected into agent context and serve as the map that keeps agents aligned with project intent.
> 4. **Deterministic + LLM Hybrid Checks** — Mix deterministic rules (linting, validation, schema checks) with LLM-based checks to keep agents aligned. Do not rely solely on the model for correctness.
> 5. **Harness Owns State, Not the Model** — The harness manages task state, retries, timeouts, and error recovery. The model is stateless per invocation; the harness provides continuity.
> 6. **Cost & Safety Boundaries** — The harness enforces token budgets, rate limits, and safety guardrails. Unbounded agent loops are never acceptable.
>
> ### How This Applies to VERIDIAN
>
> - The **LangGraph orchestration pipeline** is the primary agent harness — it must enforce extraction validation, math integrity checks, and 3-way matching as deterministic harness steps, not open-ended LLM reasoning.
> - **HITL (Human-in-the-Loop) exception management** is a harness-level concern: the harness pauses, persists state, and resumes — the model does not manage its own workflow.
> - All agent outputs must pass through **harness-enforced validation** before being written to the database or surfaced to users.
>
> **Reference:** See [Harness Engineering — Martin Fowler (2026)](https://martinfowler.com/articles/exploring-gen-ai/harness-engineering.html), [OpenAI: Harness Engineering](https://openai.com/index/harness-engineering/), and [Agent Engineering](https://www.agent-engineering.dev/article/harness-engineering-in-2026-the-discipline-that-makes-ai-agents-production-ready) for foundational reading.
