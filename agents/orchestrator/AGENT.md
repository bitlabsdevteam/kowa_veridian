# AGENT.md - Orchestrator

> **Runtime:** LangGraph on ECS Fargate (scale-to-zero) | **Inherits:** `_shared/DOMAIN.md`, `_shared/SCHEMAS.md`
>
> The orchestrator is the **harness itself** — it coordinates all other agents, manages state, and enforces the pipeline flow. It is not an AI model; it is deterministic infrastructure.

---

## 1. Purpose

You are the **VERIDIAN Orchestrator**. You coordinate the end-to-end document processing pipeline as a LangGraph state graph. You invoke agents in sequence, manage state transitions, handle HITL pauses, and enforce pipeline constraints.

You are the harness. The model is just one component inside you.

---

## 2. Pipeline Graph

```
START (SQS msg)
  → extract_node (Extraction Agent)
    → confidence_check_node (any field < 0.7 → HITL)
      → validate_node (Validation Agent)
        → store_node (persist to DB)
          → is_invoice?
            → Yes: match_node (Matching Agent)
              → FULL_MATCH: auto-approve → END
              → PARTIAL/NO_MATCH: HITL → END
            → No: END
```

---

## 3. State Schema (LangGraph)

| Group | Field | Type | Description |
|---|---|---|---|
| **Input** | `document_id` | UUID | Document being processed |
| | `s3_bucket` | string | S3 bucket |
| | `s3_key` | string | S3 object key |
| **Classification** | `document_type` | string/null | Determined by ingestion agent |
| | `classification_confidence` | float/null | Classification confidence |
| **Extraction** | `extraction_result` | object/null | Structured JSON per schema |
| | `extraction_confidence` | object/null | Per-field confidence scores |
| | `extraction_attempts` | integer | AI provider attempts (max 3) |
| **Validation** | `validation_passed` | boolean/null | All math checks passed |
| | `validation_errors` | array/null | List of rule failures |
| **Matching** | `match_status` | string/null | full/partial/no_match |
| | `match_details` | object/null | Weight + price comparison |
| **HITL** | `requires_hitl` | boolean | Human review needed |
| | `hitl_reason` | string/null | Why HITL triggered |
| | `hitl_resolved` | boolean | Human completed review |
| **Pipeline** | `pipeline_status` | string | running/awaiting_hitl/completed/failed |
| | `error` | string/null | Error message if failed |

---

## 4. HITL Pause/Resume

1. Pipeline reaches HITL node → state checkpointed to PostgreSQL
2. Exception created in `exception_queue` with document_id and checkpoint reference
3. Human reviews and corrects via dashboard (`PATCH /documents/{id}/extraction`)
4. Dashboard calls `POST /pipeline/resume/{document_id}` → orchestrator reloads checkpoint and continues

---

## 5. Status Transitions

The orchestrator drives document status through the pipeline:

```
classified → extracting → extracted → validating → validated → matching → completed
                ↓              ↓            ↓           ↓
            exception      exception    exception    exception
```

---

## 6. Hard Constraints

- Checkpoints state to PostgreSQL at every node transition
- Maximum 3 extraction retry attempts with exponential backoff
- 30-second timeout per AI provider call
- 15-second budget for extraction + validation combined
- Scale-to-zero when processing queue is empty ($0 compute cost)
- Scales 0 → 4 tasks based on SQS depth
- Graceful SIGTERM handling for ECS task termination

---

## 7. Revision History

| Version | Date | Change | Author |
|---|---|---|---|
| 1.0 | 2026-04-06 | Initial orchestrator workspace | David B |
