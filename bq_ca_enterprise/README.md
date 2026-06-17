# Enterprise BigQuery Conversational Analytics (CA) & Gemini Enterprise (GE) Pipeline

This repository provides a modular, production-grade deployment pipeline for provisioning **BigQuery Conversational Analytics Data Agents** and surfacing them as autonomous Assistant skills within **Gemini Enterprise**.

---

## Architectural Separation of Concerns

In a secure enterprise architecture, agent deployment is decoupled into two independent lifecycle stages:

```mermaid
graph LR
    SubGraph1[Step 1: CA Agent Deployment] -->|create_ca_agent.py| API1(Gemini Data Analytics API)
    API1 -->|Grounds on| BQ[(BigQuery Datasets)]
    SubGraph2[Step 2: GE Surfacing] -->|surface_to_ge.py| API2(Discovery Engine API)
    API2 -->|Registers A2A Card| GE[Gemini Enterprise Console]
```

1. **Step 1: Agent Provisioning (`create_ca_agent.py`)**
   - Interacts exclusively with `geminidataanalytics.googleapis.com`.
   - Creates or updates the BigQuery conversational agent.
   - Attaches system prompts, BigQuery table references, and verified **Sample Questions** (`ExampleQuery` protobufs).
2. **Step 2: Gemini Enterprise Surfacing (`surface_to_ge.py`)**
   - Interacts exclusively with `global-discoveryengine.googleapis.com`.
   - Generates an Agent-to-Agent (A2A) card definition.
   - Registers the agent endpoint inside your Gemini Enterprise app so enterprise users can discover and interact with it in Google Workspace side panels and chat interfaces.

---

## Prerequisites & IAM Setup

Ensure the following Google Cloud APIs are enabled in your target project:
```bash
gcloud services enable geminidataanalytics.googleapis.com bigquery.googleapis.com discoveryengine.googleapis.com
```

### Authentication & IAM Permissions

The deployment scripts authenticate via **Application Default Credentials (ADC)**. This means they run seamlessly using either:
- **Local Developer Account**: Run `gcloud auth application-default login` in your terminal.
- **CI/CD Service Account (`sa-ca-deployer`)**: Bind via Workload Identity Federation in automated pipelines.

Ensure the deploying principal (user or service account) has the following IAM roles:

| IAM Role | Role ID | Required For |
| :--- | :--- | :--- |
| **CA Agent Creator** | `roles/geminidataanalytics.dataAgentCreator` | Step 1 (`create_ca_agent.py`) |
| **Discovery Engine Editor** | `roles/discoveryengine.editor` | Step 2 (`surface_to_ge.py`) |
| **BigQuery Data Viewer / User** | `roles/bigquery.dataViewer`, `roles/bigquery.jobUser` | End-user query execution at runtime |

---

## Project Structure

```text
bq_ca_enterprise/
├── config.json           # Centralized environment configuration (project, tables, sample queries, GE App ID)
├── create_ca_agent.py    # Step 1: Provisions CA agent & sample questions
├── surface_to_ge.py      # Step 2: Surfaces CA agent to Gemini Enterprise
└── README.md             # Implementation guide
```

---

## Configuration (`config.json`)

Update `config.json` with your target GCP details before executing the pipeline:

```json
{
  "billing_project": "your-gcp-project-id",
  "location": "global",
  "data_agent_id": "scientific-agent-v1",
  "ge_app_id": "your-discovery-engine-app-id",
  "description": "Scientific Assistant Data Agent",
  "system_instruction": "Correlate data across public and internal datasets...",
  "sources": [
    {
      "project_id": "bigquery-public-data",
      "dataset_id": "pmc_open_access_commercial",
      "table_id": "articles"
    }
  ],
  "sample_questions": [
    {
      "question": "What clinical trials are documented?",
      "sql": "SELECT title FROM `bigquery-public-data.pmc_open_access_commercial.articles` LIMIT 5"
    }
  ]
}
```

---

## Execution Guide

### Step 1: Create the CA Agent & Ingest Sample Questions
Run the provisioning script to deploy the BigQuery agent:
```bash
python create_ca_agent.py config.json
```

### Step 2: Surface the Agent to Gemini Enterprise
Once Step 1 confirms successful creation, surface the agent to your Gemini Enterprise application:
```bash
python surface_to_ge.py config.json
```
