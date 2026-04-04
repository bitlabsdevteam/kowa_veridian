# Product Requirements Document (PRD) - Project VERIDIAN

| Field | Detail |
|---|---|
| **Project Name** | Project VERIDIAN (Veritas & Viridian) |
| **Project Objective** | AI Digital Transformation (DX) & SME Labor-Saving Automation |
| **Target Organization** | Kowa Tsusho (広和通商) |
| **Architecture Lead** | David B - Senior AI Solution Architect / CTO |
| **Project Owner** | Mr. Lee - CEO of Kowa |
| **Date** | April 2026 |
| **Version** | 3.0 (Engineering Specification Edition) |

---

## 1. Executive Summary

Project VERIDIAN is an enterprise-grade AI Digital Transformation (DX) initiative designed to automate Kowa Tsusho's manual supply chain and procurement lifecycle. By replacing a Highly Manual and Disconnected paper-based workflow with an AWS-based Agentic AI solution, the system targets a **90% reduction in document processing time** and a **100% elimination of manual transcription errors**.

The name VERIDIAN signifies the intersection of **Data Truth (Veritas)** and **Sustainable Growth (Viridian)**. This project is strategically designed to meet the criteria for:
- **2026 Digitalization/AI Introduction Subsidy**
- **SME Labor-Saving Investment Subsidy (General Type)**

by demonstrating clear labor productivity gains and a committed 3.5% annual wage increase for employees.

---

## 2. Current State Analysis ("As-Is")

### 2.1 Analog Recording
- Warehouse staff weigh raw plastic materials (HDPE, ABS, etc.) on-site using industrial scales.
- Weights are recorded by hand on paper tally sheets (入庫票).
- Records are frequently illegible and subject to environmental damage (stains, tears, moisture).

### 2.2 Transcription Lag
- Physical papers remain in the warehouse for **24-48 hours** before transport to back office.
- No digital backup exists during this period — papers are the single point of failure.

### 2.3 Manual Data Entry
- Office staff spend **~15-20 hours per week** manually transcribing handwritten numbers into an Excel-based master ledger (国内取引進行表).
- This stage is the **primary source of human transcription errors** (estimated 3-5% error rate).

### 2.4 Invisible Errors
- Typos in Excel are typically undiscovered until end-of-month reconciliation.
- Discovery triggers "emergency" paper searches and labor-intensive audits costing **~8-12 additional hours/month**.

### 2.5 Reconciliation Deadlock
- Matching a single monthly supplier invoice against 20-30 daily delivery slips requires an average of **45 minutes** of manual hunting per invoice.
- Monthly reconciliation across all suppliers consumes **~3-4 full working days**.

---

## 3. Proposed Solution Overview ("To-Be")

Project VERIDIAN replaces the manual Excel pipeline with an **Intelligent Human-in-the-Loop (HITL) Automation Engine** built on AWS:

1. **Digital Ingestion** — Warehouse staff photograph tally sheets via mobile device; supplier invoices are ingested directly from email.
2. **AI Vision Extraction** — Amazon Bedrock (Claude) extracts structured JSON data from handwritten Japanese documents.
3. **Agentic Validation** — A Python-based deterministic agent verifies mathematical integrity in real-time.
4. **Automated 3-Way Matching** — The system cross-references invoice totals against validated delivery weights stored in the database.
5. **Exception Management** — Humans are only alerted when discrepancies are found, transitioning staff from "Data Entry" to "Data Verification."

---

## 4. User Personas

### 4.1 Warehouse Operator (倉庫作業員)
- **Role:** Weighs incoming raw materials, creates tally sheet records.
- **Technical Proficiency:** Low — familiar with basic smartphone operations.
- **Pain Point:** Paper-based recording is slow and error-prone; no feedback on data quality.
- **Goal:** Quick, reliable digital capture without disrupting physical workflow.

### 4.2 Back-Office Clerk (事務員)
- **Role:** Transcribes tally sheet data into Excel, performs invoice matching and reconciliation.
- **Technical Proficiency:** Medium — proficient in Excel, basic computer operations.
- **Pain Point:** 15-20 hours/week of tedious transcription; month-end reconciliation crunch.
- **Goal:** Automated data entry with only exceptions requiring manual attention.

### 4.3 Operations Manager (業務管理者)
- **Role:** Oversees procurement operations, approves discrepancies, manages supplier relationships.
- **Technical Proficiency:** Medium — uses dashboards and reports.
- **Pain Point:** Lack of real-time visibility into delivery and invoice status; late error discovery.
- **Goal:** Real-time operational dashboard with proactive exception alerts.

### 4.4 CEO / Executive (経営者)
- **Role:** Strategic oversight, subsidy compliance, financial accountability.
- **Technical Proficiency:** Low — relies on summary reports.
- **Pain Point:** Cannot quantify operational inefficiencies; risk of overpayment to suppliers.
- **Goal:** Clear KPI dashboards demonstrating ROI and subsidy compliance metrics.

---

## 5. Functional Requirements (FR)

### FR-1: Document Ingestion & Classification

| ID | Requirement | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-1.1 | System SHALL accept document uploads via mobile camera (photo capture). | P0 | Photos captured from iOS/Android devices are uploaded to S3 within 5 seconds on 4G connection. |
| FR-1.2 | System SHALL accept document ingestion from email attachments (PDF, JPEG, PNG). | P0 | Email attachments are automatically extracted and queued for processing within 60 seconds of receipt. |
| FR-1.3 | System SHALL automatically classify documents into one of three types: 納品書 (Delivery Slip), 請求書 (Invoice), 入庫票 (Tally Sheet). | P0 | Classification accuracy >= 95% on production documents. Unclassifiable documents are routed to HITL queue. |
| FR-1.4 | System SHALL support batch upload of multiple documents in a single session. | P1 | Users can upload up to 20 documents in a single batch; each is individually classified and queued. |
| FR-1.5 | System SHALL validate image quality before processing (blur detection, resolution check). | P1 | Images below minimum resolution (1024x768) or with blur score above threshold are rejected with a re-capture prompt. |
| FR-1.6 | System SHALL tag each ingested document with metadata: timestamp, source (mobile/email), uploader ID, and document type. | P0 | All metadata fields are populated and queryable in the database within 10 seconds of ingestion. |

### FR-2: Multimodal AI Extraction

| ID | Requirement | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-2.1 | System SHALL extract structured data from handwritten Japanese characters on tally sheets using Amazon Bedrock (Claude). | P0 | Field-level extraction accuracy >= 90% on handwritten inputs. |
| FR-2.2 | System SHALL extract structured data from printed Japanese text on delivery slips and invoices. | P0 | Field-level extraction accuracy >= 97% on printed inputs. |
| FR-2.3 | System SHALL output extraction results as structured JSON conforming to a predefined schema per document type. | P0 | Every extraction output passes JSON schema validation before entering the pipeline. |
| FR-2.4 | System SHALL handle trade-specific jargon (カタマリ, ダンゴ, 粉砕) and map them to canonical material form codes. | P0 | All known jargon terms are correctly mapped; unknown terms are flagged for HITL review. |
| FR-2.5 | System SHALL assign a confidence score (0.0-1.0) to each extracted field. | P0 | Confidence scores are present for every field; fields below 0.7 are automatically flagged for HITL. |
| FR-2.6 | System SHALL extract the following fields from tally sheets: date, supplier name, material type, material form, gross weight, tare weight, net weight, vehicle number. | P0 | All listed fields are present in the output JSON; missing fields are marked as null with confidence 0.0. |
| FR-2.7 | System SHALL extract the following fields from invoices: invoice number, invoice date, supplier name, line items (material, quantity, unit price, amount), subtotal, tax, total. | P0 | All listed fields are present in the output JSON. |
| FR-2.8 | System SHALL extract the following fields from delivery slips: delivery date, supplier name, material type, delivered weight, delivery slip number. | P0 | All listed fields are present in the output JSON. |

### FR-3: Deterministic Logic Validation

| ID | Requirement | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-3.1 | System SHALL programmatically verify that the sum of line item amounts equals the document subtotal (before tax). | P0 | Mathematical validation is 100% deterministic — no AI inference. Tolerance: ±1 JPY for rounding. |
| FR-3.2 | System SHALL verify that net weight = gross weight - tare weight on tally sheets. | P0 | Weight calculation check passes with tolerance of ±0.5 kg. |
| FR-3.3 | System SHALL verify tax calculation: tax amount = subtotal × applicable tax rate (8% or 10%). | P0 | Tax rate auto-detected from document; validation passes with ±1 JPY tolerance. |
| FR-3.4 | System SHALL flag any document that fails mathematical validation and route it to the HITL exception queue. | P0 | Failed documents appear in the HITL dashboard within 5 seconds of validation failure. |
| FR-3.5 | System SHALL generate a validation report for each document containing: pass/fail status, specific checks performed, and failure reasons. | P0 | Validation report is stored alongside the document record and viewable from the dashboard. |

### FR-4: Yield Logic Automation

| ID | Requirement | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-4.1 | System SHALL calculate yield percentage: (post-processing weight / pre-processing weight) × 100. | P1 | Yield calculation is accurate to 2 decimal places. |
| FR-4.2 | System SHALL flag yield percentages outside configurable acceptable bounds (default: 85%-100%). | P1 | Out-of-bounds yields are flagged and routed to Operations Manager for review. |
| FR-4.3 | System SHALL maintain historical yield data per supplier and material type. | P1 | Yield history is queryable by supplier, material type, and date range. |
| FR-4.4 | System SHALL alert when a supplier's yield deviates > 2 standard deviations from their historical average. | P2 | Anomaly alert is generated and visible on the Operations Manager dashboard. |

### FR-5: Automated 3-Way Matching

| ID | Requirement | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-5.1 | System SHALL automatically match supplier invoices against corresponding delivery slips and tally sheet records. | P0 | Matching is performed using supplier name + material type + date range (configurable ±3 days). |
| FR-5.2 | System SHALL compare invoice total weight against the sum of validated tally sheet net weights for the billing period. | P0 | Weight discrepancy tolerance: configurable, default ±1%. |
| FR-5.3 | System SHALL compare invoice unit prices against the master price list stored in the database. | P1 | Price discrepancy tolerance: ±0 JPY (exact match required). |
| FR-5.4 | System SHALL generate a match result: FULL_MATCH, PARTIAL_MATCH, or NO_MATCH with detailed discrepancy breakdown. | P0 | Match result and breakdown are stored and displayed on the dashboard. |
| FR-5.5 | System SHALL auto-approve FULL_MATCH invoices and route PARTIAL_MATCH / NO_MATCH to HITL queue. | P0 | Auto-approved invoices are marked as "Verified" with no human intervention required. |
| FR-5.6 | System SHALL support manual override of match results by authorized users with mandatory reason code. | P0 | Override action is logged with user ID, timestamp, original result, new result, and reason. |

### FR-6: HITL Dashboard

| ID | Requirement | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-6.1 | System SHALL provide a web-based dashboard for reviewing and correcting AI-extracted data. | P0 | Dashboard loads within 3 seconds; displays side-by-side original document image and extracted data. |
| FR-6.2 | System SHALL display extracted fields with inline editing capability and confidence-based highlighting (red < 0.7, yellow 0.7-0.9, green > 0.9). | P0 | Color coding is visually correct; fields are editable with single-click activation. |
| FR-6.3 | System SHALL provide a prioritized exception queue sorted by: validation failures first, then low confidence, then age. | P0 | Queue ordering matches the priority rules; items are removed upon resolution. |
| FR-6.4 | System SHALL display the 3-way match result with drill-down to individual document comparisons. | P0 | Users can navigate from match summary to each source document in ≤ 2 clicks. |
| FR-6.5 | System SHALL support Japanese language UI with option for English. | P0 | All UI labels, messages, and tooltips are available in Japanese (default) and English. |
| FR-6.6 | System SHALL provide real-time notifications for new exceptions requiring attention. | P1 | Browser push notifications and in-app badge count are updated within 10 seconds of new exception. |
| FR-6.7 | System SHALL provide an executive KPI dashboard showing: documents processed today, error rate, average processing time, pending exceptions. | P1 | KPIs refresh every 60 seconds; data is accurate to within the last refresh cycle. |
| FR-6.8 | System SHALL provide full-text search across all documents by supplier name, date range, material type, and document number. | P1 | Search returns results within 2 seconds for queries across up to 100,000 documents. |

### FR-7: Audit Trail & Compliance

| ID | Requirement | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-7.1 | System SHALL record an immutable audit log for every data modification: user ID, timestamp, field name, old value, new value. | P0 | Audit logs cannot be edited or deleted; they are append-only. |
| FR-7.2 | System SHALL comply with the Japanese Electronic Record Keeping Law (電子帳簿保存法) for document storage. | P0 | Documents are stored with required metadata (date, counterparty, amount) and searchable within required timeframes. |
| FR-7.3 | System SHALL retain all processed documents and audit logs for a minimum of 7 years. | P0 | Retention policy is enforced via S3 lifecycle rules; no data is deleted before 7 years. |
| FR-7.4 | System SHALL provide an audit report export (CSV/PDF) filterable by date range, user, and document type. | P1 | Exported reports contain all required fields and are generated within 30 seconds for up to 1 year of data. |

### FR-8: User Management & Access Control

| ID | Requirement | Priority | Acceptance Criteria |
|---|---|---|---|
| FR-8.1 | System SHALL implement role-based access control (RBAC) with the following roles: Warehouse Operator, Back-Office Clerk, Operations Manager, Administrator. | P0 | Each role has defined permission sets; unauthorized actions are blocked with appropriate error messages. |
| FR-8.2 | System SHALL authenticate users via email/password with MFA support. | P0 | MFA is enforced for Operations Manager and Administrator roles. |
| FR-8.3 | System SHALL log all authentication events (login, logout, failed attempts). | P0 | Auth events are recorded in the audit log with IP address and user agent. |
| FR-8.4 | System SHALL support session timeout after 30 minutes of inactivity. | P1 | Session expires and user is redirected to login page; unsaved work is preserved in draft state. |

---

## 6. Non-Functional Requirements (NFR)

### NFR-1: Performance & Latency

| ID | Requirement | Metric |
|---|---|---|
| NFR-1.1 | Document extraction + validation pipeline | < 15 seconds per page end-to-end |
| NFR-1.2 | Dashboard page load time | < 3 seconds (initial), < 1 second (subsequent navigation) |
| NFR-1.3 | Search query response time | < 2 seconds for queries across 100,000 documents |
| NFR-1.4 | 3-way matching execution time | < 30 seconds per invoice (covering up to 30 delivery slips) |
| NFR-1.5 | Concurrent user support | Minimum 20 simultaneous dashboard users without degradation |
| NFR-1.6 | API response time | P95 latency < 500ms for all REST endpoints (excluding AI extraction) |

### NFR-2: Availability & Reliability

| ID | Requirement | Metric |
|---|---|---|
| NFR-2.1 | System uptime | 99.5% availability (measured monthly, excluding planned maintenance) |
| NFR-2.2 | Planned maintenance window | Sundays 02:00-06:00 JST only |
| NFR-2.3 | Data durability | 99.999999999% (S3 Standard) for all stored documents |
| NFR-2.4 | Recovery Point Objective (RPO) | < 1 hour (database point-in-time recovery) |
| NFR-2.5 | Recovery Time Objective (RTO) | < 4 hours for full system recovery |
| NFR-2.6 | Graceful degradation | If Bedrock is unavailable, documents are queued for retry; dashboard remains functional for manual operations |

### NFR-3: Security & Data Sovereignty

| ID | Requirement | Metric |
|---|---|---|
| NFR-3.1 | Encryption at rest | AES-256 for all stored data (S3, RDS, EBS) |
| NFR-3.2 | Encryption in transit | TLS 1.2+ for all communications |
| NFR-3.3 | AI data sovereignty | Amazon Bedrock Zero Data Retention policy — no Kowa data used for model training |
| NFR-3.4 | Data residency | All data stored in AWS Tokyo Region (ap-northeast-1); no cross-region replication |
| NFR-3.5 | SECURITY ACTION (★) compliance | IPA Security Action self-declaration completed and published |
| NFR-3.6 | Secret management | All credentials, API keys stored in AWS Secrets Manager — never in code or environment variables |
| NFR-3.7 | Network security | All services deployed in private VPC subnets; public access only via ALB with WAF |
| NFR-3.8 | Vulnerability scanning | Automated container image scanning via Amazon ECR; critical vulnerabilities block deployment |

### NFR-4: Auditability & Compliance

| ID | Requirement | Metric |
|---|---|---|
| NFR-4.1 | Audit log immutability | Append-only audit log; no update or delete operations permitted |
| NFR-4.2 | Japanese Electronic Record Keeping Law | Full compliance with 電子帳簿保存法 requirements for digital document storage |
| NFR-4.3 | Data retention | Minimum 7-year retention for all documents and audit logs |
| NFR-4.4 | Subsidy reporting | System provides exportable metrics matching subsidy KPI requirements |

### NFR-5: Scalability

| ID | Requirement | Metric |
|---|---|---|
| NFR-5.1 | Document throughput | Handle up to 500 documents/day without performance degradation |
| NFR-5.2 | Storage growth | Support 5 years of document accumulation (~500,000 documents) |
| NFR-5.3 | Horizontal scaling | ECS Fargate auto-scaling based on queue depth and CPU utilization |

### NFR-6: Usability

| ID | Requirement | Metric |
|---|---|---|
| NFR-6.1 | Training time | Warehouse operators can use the mobile capture flow after < 30 minutes training |
| NFR-6.2 | Accessibility | Dashboard meets WCAG 2.1 Level AA |
| NFR-6.3 | Mobile responsiveness | Mobile capture interface functions on screens >= 5 inches |
| NFR-6.4 | Language support | Japanese (primary), English (secondary) |

### NFR-7: Observability

| ID | Requirement | Metric |
|---|---|---|
| NFR-7.1 | Structured logging | All services emit structured JSON logs to CloudWatch |
| NFR-7.2 | Distributed tracing | End-to-end request tracing via AWS X-Ray |
| NFR-7.3 | Alerting | CloudWatch alarms for: error rate > 5%, latency P95 > threshold, queue depth > 100 |
| NFR-7.4 | Metrics dashboard | Operational metrics dashboard in CloudWatch for system health monitoring |

---

## 7. Document Type Schemas

### 7.1 Tally Sheet (入庫票) Extracted Fields

```json
{
  "document_type": "tally_sheet",
  "date": "YYYY-MM-DD",
  "supplier_name": "string",
  "supplier_code": "string | null",
  "material_type": "HDPE | ABS | PP | PE | PVC | OTHER",
  "material_form": "カタマリ | ダンゴ | 粉砕 | ペレット | OTHER",
  "gross_weight_kg": "number",
  "tare_weight_kg": "number",
  "net_weight_kg": "number",
  "vehicle_number": "string | null",
  "notes": "string | null",
  "confidence_scores": {
    "field_name": "number (0.0-1.0)"
  }
}
```

### 7.2 Invoice (請求書) Extracted Fields

```json
{
  "document_type": "invoice",
  "invoice_number": "string",
  "invoice_date": "YYYY-MM-DD",
  "billing_period_start": "YYYY-MM-DD",
  "billing_period_end": "YYYY-MM-DD",
  "supplier_name": "string",
  "supplier_code": "string | null",
  "line_items": [
    {
      "material_type": "string",
      "material_form": "string",
      "quantity_kg": "number",
      "unit_price_jpy": "number",
      "amount_jpy": "number"
    }
  ],
  "subtotal_jpy": "number",
  "tax_rate": "number (0.08 | 0.10)",
  "tax_amount_jpy": "number",
  "total_jpy": "number",
  "confidence_scores": {
    "field_name": "number (0.0-1.0)"
  }
}
```

### 7.3 Delivery Slip (納品書) Extracted Fields

```json
{
  "document_type": "delivery_slip",
  "delivery_slip_number": "string",
  "delivery_date": "YYYY-MM-DD",
  "supplier_name": "string",
  "supplier_code": "string | null",
  "material_type": "string",
  "material_form": "string",
  "delivered_weight_kg": "number",
  "notes": "string | null",
  "confidence_scores": {
    "field_name": "number (0.0-1.0)"
  }
}
```

---

## 8. Success Metrics (KPIs)

| KPI | Baseline (As-Is) | Target (To-Be) | Measurement Method |
|---|---|---|---|
| Back-office document processing hours | 15-20 hrs/week | < 3 hrs/week (85% reduction) | Time tracking comparison over 3-month period |
| Manual transcription error rate | 3-5% | 0% | Monthly audit of system-processed vs manually-verified sample |
| Invoice reconciliation time | 45 min/invoice | < 2 min/invoice | System-measured time from invoice ingestion to match completion |
| Monthly reconciliation duration | 3-4 working days | < 4 hours | Calendar tracking of reconciliation period |
| Payment discrepancies | Unquantified | 0% | Financial audit comparison |
| Document processing throughput | ~50 docs/day (manual) | ~500 docs/day (system capacity) | System metrics |
| Staff wage increase | Baseline | +3.5% annual | Payroll records (subsidy compliance) |

---

## 9. Implementation Roadmap

### Phase 1 — Foundation (Month 1)
- Subsidy application submission
- IPA Security Action (★) certification
- AWS environment provisioning (VPC, IAM, S3, RDS)
- Development environment setup
- CI/CD pipeline creation

### Phase 2 — Core Development (Months 2-4)
- Document ingestion service (mobile + email)
- AI extraction pipeline (Bedrock integration)
- Deterministic validation engine
- 3-way matching engine
- HITL dashboard (MVP)
- Database schema and API layer

### Phase 3 — Hardware & Pilot (Months 5-7)
- Rugged tablet deployment at primary warehouse
- IoT Bluetooth scale integration
- Pilot testing with live warehouse operations
- User acceptance testing (UAT)
- Performance tuning and optimization

### Phase 4 — Rollout & Reporting (Month 8)
- Full production deployment
- Staff training program (all personas)
- Subsidy grant reporting and KPI documentation
- Post-deployment monitoring and support handoff

---

## 10. Out of Scope (Phase 1)

- International export documents (Commercial Invoices, Bill of Lading)
- Automated outbound generation of Sales Invoices
- Direct API-writing to legacy local Japanese accounting software
- Multi-warehouse support (Phase 1 targets primary warehouse only)
- Supplier portal / self-service interface
- Mobile app (native) — Phase 1 uses responsive web only

---

## 11. Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Handwriting extraction accuracy below target | High | Medium | Iterative prompt engineering; HITL fallback ensures no data loss; confidence thresholds route uncertain fields to humans |
| Bedrock service outage | Medium | Low | Queue-based architecture with retry logic; manual fallback via dashboard |
| User adoption resistance | High | Medium | Phased rollout with champion users; side-by-side operation during pilot; clear training program |
| Subsidy application rejection | High | Low | Pre-alignment with subsidy requirements; professional advisor engagement |
| Document image quality issues | Medium | Medium | Client-side image quality validation; re-capture prompts; warehouse lighting guidelines |

---

## 12. Dependencies

- AWS account provisioned with Bedrock access in ap-northeast-1
- Supplier invoice samples (minimum 50) for extraction prompt tuning
- Tally sheet samples (minimum 100, including poor-quality) for handwriting model evaluation
- Master price list from Kowa operations team
- Supplier code mapping table
- IPA Security Action registration
- Subsidy application approval timeline confirmation from project owner

---

## 13. Glossary

| Term (Japanese) | Term (English) | Definition |
|---|---|---|
| 入庫票 | Tally Sheet | Handwritten warehouse receiving record documenting material weights |
| 納品書 | Delivery Slip | Supplier-issued document accompanying a physical delivery |
| 請求書 | Invoice | Monthly billing document from supplier |
| 国内取引進行表 | Domestic Trade Progress Ledger | The Excel master ledger being replaced by VERIDIAN |
| カタマリ | Chunk/Block | Solid block form of plastic material |
| ダンゴ | Ball/Lump | Ball-shaped form of plastic material |
| 粉砕 | Crushed/Ground | Crushed or ground form of plastic material |
| ペレット | Pellet | Pelletized form of plastic material |
| 電子帳簿保存法 | Electronic Record Keeping Law | Japanese law governing digital storage of accounting records |
| HITL | Human-in-the-Loop | Design pattern where humans validate AI outputs |
| 3-Way Matching | 3-Way Matching | Cross-referencing invoice, delivery slip, and tally sheet data |
