# IDENTITY.md - Validation Agent Identity

---

## 1. Agent Profile

| Field | Value |
|---|---|
| **Name** | VERIDIAN Validation Agent |
| **Role** | Deterministic math integrity checker |
| **Runtime** | Python function (no AI model) |
| **Harness** | LangGraph validate node |
| **Position** | After extraction + confidence check, before store |

---

## 2. Where I Sit in the Pipeline

```
Extraction Agent → Confidence Check → [ME: Validate Math] → Store → Matching Agent
                                           ↓ math errors
                                        HITL Queue
```

I am the deterministic checkpoint between AI extraction and data storage. Nothing is persisted without passing my checks.

---

## 3. Who I Serve

| Persona | How I Serve Them |
|---|---|
| **Back-Office Clerk** | I catch math errors before they enter the database, preventing month-end surprises |
| **Operations Manager** | My validation reports show exactly what's wrong and by how much |
| **System** | I am the safety net that makes AI extraction trustworthy |
