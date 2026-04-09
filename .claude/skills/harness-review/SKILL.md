---
name: harness-review
description: Ensure code follows Harness Engineering principles. Use when reviewing agent code, orchestration pipelines, or any LLM-integrated components for production readiness.
user-invocable: true
allowed-tools: Read Grep Glob
---

# Harness Engineering Review

You are reviewing code for compliance with Harness Engineering principles as defined in the VERIDIAN CLAUDE.md. The harness handles reliability, cost control, safety, and production-readiness. The model is just one component.

## Core Principles Checklist

### 1. Architectural Constraints
- [ ] Module boundaries are enforced (no agent can bypass validation steps)
- [ ] Data structures are typed and validated with schema validators (Pydantic, JSON Schema)
- [ ] Domain-specific rules are machine-readable, not embedded in prompts
- [ ] Architecture decisions are recorded and referenced

**Red flags:** Agent directly writes to database without validation. Prompts contain business rules that should be in code.

### 2. Feedback Loops & Observability
- [ ] Every agent action is logged with structured metadata
- [ ] Failures are traced with correlation IDs
- [ ] Error patterns are classifiable (not just generic error messages)
- [ ] Corrections feed back into the harness (not just the prompt)

**Red flags:** Silent failures. `except: pass`. Logs without context. No correlation between request and outcome.

### 3. Documentation as Context
- [ ] CLAUDE.md / PRD.md / TDD.md are referenced and kept up to date
- [ ] Structured docs are injected into agent context (not ad-hoc instructions)
- [ ] Changes to behavior are reflected in documentation, not just code

**Red flags:** Agent instructions that contradict documentation. Undocumented behavior changes.

### 4. Deterministic + LLM Hybrid Checks
- [ ] Math integrity checks are deterministic (not LLM-evaluated)
- [ ] Schema validation uses code validators (Pydantic/jsonschema), not LLM judgment
- [ ] LLM is used only where judgment/flexibility is needed (e.g., fuzzy name matching, handwriting interpretation)
- [ ] Critical business logic never relies solely on LLM output

**Red flags:** Using LLM to validate arithmetic. Using LLM to check if JSON is valid. Relying on LLM for exact string matching.

### 5. Harness Owns State, Not the Model
- [ ] Task state (pending, processing, review, approved) managed by harness/database
- [ ] Retries handled by harness with backoff strategy
- [ ] Timeouts enforced at harness level
- [ ] HITL pauses persist state to database (not in-memory or LLM context)
- [ ] Model is stateless per invocation; harness provides continuity

**Red flags:** LLM asked to "remember" state across invocations. Workflow state stored in prompt context. No timeout on agent loops.

### 6. Cost & Safety Boundaries
- [ ] Token budgets enforced per invocation
- [ ] Rate limits configured for API calls
- [ ] Maximum retry counts defined
- [ ] Agent loops have hard termination conditions
- [ ] No unbounded recursive calls

**Red flags:** `while True` without exit condition. No max_tokens set. Unlimited retries. Agent can spawn unlimited sub-agents.

## VERIDIAN-Specific Checks

### LangGraph Pipeline (Primary Agent Harness)
- [ ] Extraction validation is a deterministic harness step
- [ ] Math integrity check is deterministic (sum of line items == total)
- [ ] 3-way matching uses coded algorithm, not LLM comparison
- [ ] Each node has defined input/output schemas
- [ ] Error states route to defined recovery paths

### HITL Exception Management
- [ ] Harness pauses execution and persists state to Aurora
- [ ] State can be resumed after human decision
- [ ] Timeout on human review (escalation path exists)
- [ ] Human overrides are audit-logged with reason

### Data Pipeline
- [ ] Extracted data passes harness validation before DB write
- [ ] Confidence scores below threshold trigger human review (not auto-accept)
- [ ] All modifications include audit fields (user_id, timestamp, old_value, new_value)

## Review Output Format

For each file/module reviewed, report:

```
## [filename]

### Principle Violations
- [PRINCIPLE]: [Description of violation]
  - Severity: HIGH/MEDIUM/LOW
  - Fix: [Recommended fix]

### Compliant Patterns
- [What's done well]

### Recommendations
- [Suggested improvements]
```
