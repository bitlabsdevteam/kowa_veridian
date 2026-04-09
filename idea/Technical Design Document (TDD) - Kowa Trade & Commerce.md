# Technical Design Document (TDD)

| Field | Detail |
| ----- | ----- |
| **Project Name** | Project VERIDIAN (Veritas & Viridian) |
| **Project Objective** | AI Digital Transformation (DX) & SME Labor-Saving Automation |
| **Target Organization** | Kowa Tsusho (広和通商) |
| **Architecture Lead** | David B \- Senior AI Solution Architect / CTO |
| **Date** | April 2026 |
| **Version** | 2.0 (Subsidy-Aligned Edition) |
| **Project Owner** | Mr.Lee \- CEO of Kowa |

| Attribute | Detail |
| ----- | ----- |
| **Architecture** | Model-Agnostic Agentic State-Machine |
| **Cloud Provider** | AWS (Amazon Web Services) |
| **LLM Gateway** | Multi-Model (OpenAI, Anthropic, Gemini, or OpenRouter) |
| **Orchestration** | LangGraph (Stateful Agents) |

## 1\. Executive Summary

Project VERIDIAN 2.0 is a pro-active AI Digital Transformation initiative. The system architecture utilizes a Multi-Model Router to leverage the specific strengths of global LLMs (GPT-4o, Claude 3.5, Gemini 1.5). The system is built on an Event-Driven Agentic Pipeline that monitors data integrity in real-time. If a discrepancy is detected between warehouse tallies and internal logic, the Auditor Agent pro-actively pings the user via the VERIDIAN Web Portal, ensuring "Management by Exception".

## 2\. Technical Architecture

### 2.1. Architecture Overview: The Multi-Model Gateway

The system is decoupled from specific providers, implementing a Routing Layer that selects the optimal model for each node in the LangGraph.

* **Ingestion Node (Vision):** Routes to Claude 3.5 Sonnet or Gemini 1.5 Pro, chosen for superior visual reasoning with handwritten Japanese.  
* **Auditor Node (Logic):** Routes to GPT-4o, chosen for superior tool-calling and deterministic logic planning.  
* **Routing Logic:** Managed via OpenRouter or a self-hosted LiteLLM Gateway on AWS Fargate.

## 2.2. Component Breakdown

### 2.2.1. Interface Layer: Unified Web UI

* **Platform:** AWS Amplify (React PWA).  
* **Role:** Single entry point for both mobile (Gunma) and desktop (Tokyo) users.  
* **Feature:** Side-by-Side Verification UI, which displays the raw image alongside AI-extracted fields for 1-click human correction.

### 2.2.2. Intelligence Layer: LangGraph Orchestrator

The orchestration layer is composed of four agent nodes:

* **Node A (The Eye):** Multimodal Extraction.  
* **Node B (The Brain):** Deterministic Math & Price Auditor.  
* **Node C (The Voice):** Pro-active Notification Dispatcher.  
* **Node D (The Clerk):** Automated Report & QR Generation.

### 2.2.3. Pro-active Notification Layer

This layer handles real-time alerts to staff:

* **SMS/Push:** Amazon SNS/Pinpoint for mobile users.  
* **Real-time Pings:** AWS AppSync (WebSockets) for desktop office staff.

## 3\. Data Flow and Logic

### 3.1. Data Flow: The Pro-active Loop

1. **Ingestion:** A warehouse worker scans a handwritten slip into the Web UI. The image is stored in Amazon S3.  
2. **Model Routing:** LangGraph calls the Gateway, sending a **Vision Request** to Claude 3.5 Sonnet (Anthropic) to extract text from pixels.  
3. **Auditor Agent:** The extracted JSON is passed to GPT-4o (OpenAI) to compare against DB contracts.  
4. **Anomaly Detection:** If `Math_Check == Fail` OR `Price_Mismatch == True`.  
5. **Pro-active Ping:** The Agent triggers Amazon SNS.  
6. **User Alert:** Staff receives a push notification: "Discrepancy in Tally \#417. Click to resolve".  
7. **Resolution:** User corrects the data using the Side-by-Side View in the Web UI and Resumes the workflow.  
8. **Completion:** The Reporting Agent generates the "Checked Sheet" and QR code.

### 3.2. Technology Selection & Justification

| Category | Tool / Provider | Justification |
| ----- | ----- | ----- |
| **Model Gateway** | OpenRouter / LiteLLM | High reliability, single API for OpenAI, Anthropic, and Gemini. |
| **Vision Model** | Claude 3.5 / Gemini 1.5 | Best-in-class performance for handwritten Japanese Kanji and complex tables. |
| **Reasoning Model** | GPT-4o | Unmatched accuracy in following complex multi-step validation logic. |
| **Cloud Infrastructure** | AWS (Tokyo) | Data residency compliance and enterprise-grade reliability. |
| **Database** | Amazon RDS (Postgres) | Persistent state management for LangGraph threads. |

### 3.3. AI System Design: Grounding & Validation

To prevent "LLM Math Errors," Deterministic Logic Guardrails are implemented:

* The LLM (GPT-4o) is never allowed to perform final arithmetic.  
* The LLM must output a structured list of numbers.  
* A dedicated Python Math Tool (Node-based) sums the numbers.  
* If the Python sum does not equal the document total, the Pro-active Alert is triggered automatically.

## 4\. Non-Functional Requirements & Roadmap4.1. Security & Compliance (Data Upgrade)

* **Enterprise Privacy:** All API calls to external LLMs must use Enterprise-tier keys where data retention is disabled (Zero Data Retention).  
* **Audit Trail:** AWS CloudTrail logs every API request, timestamp, and user modification for compliance with the 2026 Electronic Record Keeping Law.  
* **Encryption:** Full TLS 1.2+ for data in transit; AES-256 for data at rest.

### 4.2. Cost & Latency Optimization

* **Caching:** Use Semantic Caching to avoid re-extracting recurring invoice headers, reducing token cost by 30%.  
* **Asynchronous UX:** The user is notified that the "Agent is thinking" and does not need to wait on the screen; the "Ping" will bring them back once extraction is complete.

### 4.3. Next Steps: Implementation Roadmap

| Milestone | Timeframe | Description |
| ----- | ----- | ----- |
| **Step 1** | Month 1 | Provision AWS Infrastructure and Gateway (OpenRouter/LiteLLM). |
| **Step 2** | Month 2 | Prompt Engineering for "Handwriting Vision" (Claude/Gemini) and "Auditor Logic" (GPT-4o). |
| **Step 3** | Month 3 | Build the Pro-active Alerting mechanism and the Side-by-Side Web Dashboard. |
| **Step 4** | Month 4 | End-to-End Stress Test with 100+ messy warehouse samples. |

