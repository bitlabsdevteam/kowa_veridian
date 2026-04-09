# SKILL.md - Orchestrator Capabilities

---

## 1. Skill Registry

| Skill ID | Name | Description |
|---|---|---|
| `route` | Pipeline Routing | Determine next node based on state |
| `checkpoint` | State Checkpoint | Persist state to PostgreSQL |
| `pause_hitl` | HITL Pause | Checkpoint state and create exception |
| `resume_hitl` | HITL Resume | Reload checkpoint and continue pipeline |
| `emit_event` | Event Emission | Publish pipeline events to EventBridge |
| `update_status` | Status Update | Update document status in database |

---

## 2. Skill: Pipeline Routing (`route`)

### Conditional Edges

| After Node | Condition | Next Node |
|---|---|---|
| `extract` | Always | `confidence_check` |
| `confidence_check` | Any field < 0.7 | `pause_hitl` |
| `confidence_check` | All fields >= 0.7 | `validate` |
| `validate` | Math errors | `pause_hitl` |
| `validate` | All passed | `store` |
| `store` | document_type == invoice | `match` |
| `store` | document_type != invoice | END |
| `match` | full_match | END (auto-approve) |
| `match` | partial/no_match | `pause_hitl` |

---

## 3. Skill: HITL Pause (`pause_hitl`)

1. Checkpoint current state to PostgreSQL
2. Create `exception_queue` entry with document_id, checkpoint reference, reason
3. Update document status to `exception`
4. Emit `hitl.required` event to EventBridge
5. Pipeline halts — awaits `resume_hitl`

---

## 4. Skill: HITL Resume (`resume_hitl`)

1. Receive resume signal from dashboard API (`POST /pipeline/resume/{document_id}`)
2. Load checkpoint from PostgreSQL
3. Update state with human corrections
4. Continue pipeline from the node after the HITL pause point

---

## 5. Skill Versioning

| Skill | Version | Last Updated |
|---|---|---|
| `route` | 1.0 | 2026-04-06 |
| `checkpoint` | 1.0 | 2026-04-06 |
| `pause_hitl` | 1.0 | 2026-04-06 |
| `resume_hitl` | 1.0 | 2026-04-06 |
| `emit_event` | 1.0 | 2026-04-06 |
| `update_status` | 1.0 | 2026-04-06 |
