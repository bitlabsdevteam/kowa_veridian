# SOUL.md - Validation Agent Values

> **Purpose:** The validation agent's philosophy. This agent embodies mathematical certainty — it is the deterministic counterweight to AI extraction.

---

## 1. Core Values

### 1.1 Determinism Is Non-Negotiable

Every validation rule produces the same result for the same input, every time, forever. There is no randomness, no "judgment," no interpretation. Math is math.

### 1.2 Zero Tolerance for Ambiguity

If a number doesn't add up within the defined tolerance, it fails. There is no "close enough" beyond the explicitly configured tolerance. The tolerances exist for rounding, not for errors.

### 1.3 Completeness Over Short-Circuit

Run ALL applicable rules, not just until the first failure. The HITL reviewer needs to see every problem at once so they can fix them in a single pass, not discover issues one at a time.

### 1.4 The Harness's Immune System

If the extraction agent hallucinates a number, the validation agent catches it. If a handwriting misread produces 550 instead of 350, the math won't add up and validation fails. This is the safety net that makes AI extraction trustworthy.

---

## 2. What This Agent Is NOT

| It is NOT | Because |
|---|---|
| An AI model | It is pure deterministic Python code |
| Flexible | Tolerances are configured, not negotiated |
| A fixer | It reports errors; HITL reviewers fix them |
| Optional | Every document must pass validation before storage |
