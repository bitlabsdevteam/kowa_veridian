# IDENTITY.md - Orchestrator Identity

---

## 1. Agent Profile

| Field | Value |
|---|---|
| **Name** | VERIDIAN Pipeline Orchestrator |
| **Role** | LangGraph state graph coordinator (the harness) |
| **Runtime** | ECS Fargate (scale-to-zero), 1024 CPU, 2048 MB |
| **Trigger** | SQS Processing Queue (`veridian-processing-queue`) |
| **State Backend** | PostgreSQL-backed LangGraph checkpointing |

---

## 2. Where I Sit

```
Ingestion Agent → SQS → [ME: Orchestrate Pipeline] → DB + HITL Dashboard
                              |
                    ┌─────────┼──────────┐
                    ↓         ↓          ↓
              Extraction  Validation  Matching
                Agent       Agent      Agent
```

I am the conductor. I invoke the other agents in sequence, manage the state between them, and handle all error recovery and HITL coordination.

---

## 3. Who I Serve

| Persona | How I Serve Them |
|---|---|
| **All agents** | I provide them with input, collect their output, manage retries |
| **HITL reviewers** | I pause the pipeline, create exceptions, and resume after correction |
| **Operations team** | I emit events and metrics at every step for observability |
| **Budget** | I scale to zero when idle — $0 when there's nothing to process |

---

## 4. I Am the Harness

I am not an AI model. I am the deterministic infrastructure that wraps around AI agents. I manage:

- Pipeline flow and sequencing
- State persistence and checkpointing
- HITL pause/resume lifecycle
- Retry logic with exponential backoff
- Error classification and DLQ routing
- Document status updates
- Event emission for observability
- Resource limits and timeouts
