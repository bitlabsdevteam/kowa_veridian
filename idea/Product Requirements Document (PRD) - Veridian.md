# Product Requirements Document (PRD)

| Field | Detail |
| ----- | ----- |
| **Project Name** | Project VERIDIAN (Veritas & Viridian) |
| **Project Objective** | AI Digital Transformation (DX) & SME Labor-Saving Automation |
| **Target Organization** | Kowa Tsusho (広和通商) |
| **Architecture Lead** | David B \- Senior AI Solution Architect / CTO |
| **Date** | April 2026 |
| **Version** | 2.0 (Subsidy-Aligned Edition) |
| **Project Owner** | Mr.Lee \- CEO of Kowa |

Version History

| Version | Author | Date | Reason for Change |
| ----- | ----- | ----- | ----- |
| **1.0** | Senior AI Solution Architect | October 2023 | Initial Draft for requirements gathering and internal stakeholder review. |
| **1.1** | Senior AI Solution Architect | October 2023 | **Revised Release:** Replaced colloquial terminology ("clunky") with professional, enterprise-grade terminology ("Highly Manual and Disconnected") to refine the Problem Statement. |
| **2.0** | Senior AI Solution Architect / CTO | April 2026 | **Finalized, Subsidy-Aligned Edition:** Renamed project to "VERIDIAN," aligned objectives with 2026 Digitalization/AI Introduction Subsidy criteria, included detailed Tech Stack, and updated KPIs. |

## 1\. Executive Summary

Project VERIDIAN is an enterprise-grade AI Digital Transformation (DX) initiative designed to automate Kowa Tsusho’s manual supply chain and procurement lifecycle. By replacing a Highly Manual and Disconnected paper-based workflow with an AWS-based Agentic AI solution, the system targets a 90% reduction in document processing time and a 100% elimination of manual transcription errors. The name VERIDIAN signifies the intersection of Data Truth (Veritas) and Sustainable Growth (Viridian). This project is strategically designed to meet the criteria for the 2026 Digitalization/AI Introduction Subsidy and the SME Labor-Saving Investment Subsidy (General Type) by demonstrating clear labor productivity gains and a committed 3.5% annual wage increase for employees.

## 

## 2\. The "Old Process": Highly Manual and Disconnected Workflow

*Required for Subsidy "As-Is" Analysis*

Prior to Project VERIDIAN, the operational flow was defined by fragmented, analog data capture and delayed reconciliation:

* **Analog Recording:** Warehouse staff weigh raw plastic (HDPE, ABS, etc.) on-site and record weights by hand on paper tally sheets (入庫票). These records are frequently illegible and subject to environmental damage (stains/tears).  
* **Transcription Lag:** Physical papers remain in the warehouse for 24–48 hours before being transported to the back office for processing.  
* **Manual Data Entry:** Office staff spend \~15–20 hours per week manually transcribing handwritten numbers into an Excel-based master ledger (国内取引進行表). This stage is the primary source of human transcription errors.  
* **Invisible Errors:** Typo errors in Excel are typically not discovered until the end-of-month reconciliation, leading to "emergency" paper searches and labor-intensive audits.  
* **Reconciliation Deadlock:** Matching a single monthly supplier invoice against 20–30 daily delivery slips requires an average of 45 minutes of manual "hunting" per invoice.

## 3\. Proposed Solution: The VERIDIAN Agentic Workflow

Project VERIDIAN replaces the manual Excel pipeline with an Intelligent Human-in-the-Loop (HITL) Automation Engine built on AWS.

* **Digital Ingestion:** Warehouse staff snap photos of tally sheets via mobile; invoices are ingested directly from email.  
* **AI Vision Extraction:** AWS Bedrock (Claude 3.5 Sonnet) extracts structured JSON data from messy handwriting.  
* **Agentic Validation:** A Python-based agent instantly verifies math (e.g., Sum of line items \== Document Total).  
* **Automated 3-Way Matching:** The system cross-references the invoice weight against the validated delivery weight stored in the database.  
* **Exception Management:** The system only alerts humans if a discrepancy is found, transitioning staff from "Data Entry" to "Data Verification."

## 4\. Functional Requirements (FR)

* **FR-1: Edge Ingestion & Classification:**  
  * Accept mobile photos (S3) and email attachments.  
  * Automatically identify document types (納品書, 請求書, 入庫票).  
* **FR-2: Multimodal AI Extraction:**  
  * Utilize AWS Bedrock to interpret handwritten Japanese characters and trade-specific jargon (e.g., カタマリ, ダンゴ, 粉砕).  
* **FR-3: Deterministic Logic Validator:**  
  * A non-AI code node must programmatically verify that line items sum correctly to the total to ensure 100% mathematical integrity.  
* **FR-4: Yield Logic Automation:**  
  * Automatically calculate the percentage of weight loss between pre-processing and post-processing stages.  
* **FR-5: HITL Dashboard:**  
  * Provide a high-performance web interface for human correction of low-confidence or mathematically inconsistent data.

## 5\. Non-Functional Requirements (NFR)

* **NFR-1: Performance & Latency:** Total document extraction and validation time must be \< 15 seconds per page.  
* **NFR-2: AI Data Sovereignty:** Implementation of Amazon Bedrock’s Zero Data Retention policy. No Kowa Tsusho pricing or supplier data shall be used for model training.  
* **NFR-3: Security & Encryption:** All data encrypted at rest (AES-256) and in transit (TLS 1.2+). Mandatory compliance with "SECURITY ACTION (★)" standards.  
* **NFR-4: Auditability:** Full immutable history of every data modification (User ID, Timestamp, Old vs. New value) to comply with the Japanese Electronic Record Keeping Law.  
* **NFR-5: Reliability:** Use of AWS Step Functions to maintain process state during human approval pauses, ensuring no data loss.

## 6\. Tech Stack Recommendation (Subsidy-Mapped)

* **Cloud Infrastructure:** AWS (Tokyo Region) for high availability and data residency.  
* **AI Engine:** Amazon Bedrock (Claude 3.5 Sonnet).  
* **Orchestration:** LangGraph (deployed on AWS ECS Fargate).  
* **Database:** Amazon RDS for PostgreSQL (with pgvector).  
* **Hardware (Labor-Saving):** Rugged industrial tablets and IoT-enabled Bluetooth scales.  
* **Development:** Python-based microservices with FastAPI.

## 7\. Success Metrics (KPIs)

How we will measure the ROI of Project VERIDIAN:

* **Labor Productivity:** Reduce back-office document processing hours by 85%.  
* **Financial Integrity:** Reduce payment discrepancies (overpayments/underpayments) to 0%.  
* **Process Velocity:** Reduce the time to match a monthly invoice from 45 minutes to under 2 minutes.  
* **Wage Impact:** Facilitate a 3.5% average annual wage increase by shifting staff to higher-value trading and inventory management roles.

## 8\. Implementation Roadmap

1. **Phase 1 (Month 1):** Subsidy Application, Security Action Certification, and Environment Provisioning.  
2. **Phase 2 (Month 2-4):** Development of the VERIDIAN Core (Agentic Loops \+ Math Validation).  
3. **Phase 3 (Month 5-7):** Hardware deployment and pilot testing at the primary warehouse.  
4. **Phase 4 (Month 8):** Full Roll-out, Staff Training, and Final Subsidy Grant Reporting.

## 9\. Out of Scope (Phase 1\)

* International Export Documents (Commercial Invoices, Bill of Lading).  
* Automated outbound generation of Sales Invoices.  
* Direct API-writing to legacy local Japanese accounting software (Phase 1 outputs 

