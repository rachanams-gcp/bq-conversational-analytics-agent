# Enterprise Architecture & Implementation Guide: BigQuery Conversational Analytics (CA)

This guide provides a detailed blueprint for implementing and promoting the **BigQuery Conversational Analytics (CA)** service for large enterprise customers. It details the architecture, security posture, Gemini Enterprise (GE) integration, and CI/CD promotion pipelines.

---

## 1. Executive Summary

BigQuery Conversational Analytics (powered by the Gemini Data Analytics API) enables enterprise users—ranging from business analysts to data scientists—to query complex datasets using natural language. 

By mapping natural language to optimized SQL or Graph Query Language (GQL), the service bridges the gap between unstructured inquiries and structured data warehouses without requiring users to write raw queries.

---

## 2. Reference Architecture & Code Analysis

Data Agents are created programmatically using the `google-cloud-gemini-data-analytics` Python library. Below is a breakdown of how the programmatic agent definition maps to GCP resources.

### Core Components of a Data Agent:
*   **API Client (`DataAgentServiceClient`)**: Communicates with the `geminidataanalytics.googleapis.com` endpoint to manage the lifecycle of data agents.
*   **Billing Project & Location**: Specifies the billing project and geographical region (e.g., `global` or specific regions like `us-central1`) where the agent registry resides.
*   **Data Agent ID**: Unique identifier for the agent resource.
*   **Datasource References (`DatasourceReferences`)**: 
    1.  **Enterprise Data Source**: `enterprise-project-id.enterprise_dataset.enterprise_table` (Mock/Demo internal business data).
    2.  **Public Data Source**: `bigquery-public-data.public_dataset.public_table` (Mock/Demo public reference data).
*   **System Instruction**: Acts as the system prompt guiding the agent's behavior, directing it on how to behave, what tables to correlate, and how to cite sources.

```mermaid
graph TD
    User([End User]) -->|Natural Language Query| Agent[Data Agent: conversational-agent-id]
    Agent -->|Gemini Reasoning| SQL[Generated SQL Query]
    SQL -->|Query Executed under User Context| BQ[BigQuery]
    BQ -->|Dataset 1: Mock Enterprise Data| enterprise_table[(enterprise_dataset.enterprise_table)]
    BQ -->|Dataset 2: Mock Public Data| public_table[(public_dataset.public_table)]
    enterprise_table -->|Data Output| Agent
    public_table -->|Data Output| Agent
    Agent -->|Synthesized Answer with Citations| User
```

---

## 3. Enterprise Architecture

In a large enterprise environment, the architecture is designed around the principles of **semantic grounding**, **metadata discovery**, and **dynamic query translation**.

```
                           +----------------------------------------+
                           |       Gemini Enterprise Client /       |
                           |     Custom Application Chat UI         |
                           +-------------------+--------------------+
                                               |
                                               v (User Query)
+----------------------------------------------+-----------------------------------------------+
| GCP Project Perimeter (VPC-SC)                                                               |
|                                                                                              |
|   +--------------------------+  System Inst.  +------------------+                           |
|   |                          +--------------->+                  |                           |
|   | Data Agent Configuration |  Golden Qs     |  Gemini Model    |                           |
|   |   (Context Registry)     +--------------->+ (Text-to-SQL/GQL)|                           |
|   |                          |  Custom Gloss. |                  |                           |
|   +--------------------------+  +------------>+--------+---------+                           |
|                                 |                      |                                     |
|                                 |                      v (SQL/GQL Query)                     |
|                                 |             +--------+---------+                           |
|                                 |             | BigQuery Engine  |                           |
|                                 |             +--------+---------+                           |
|                                 |                      |                                     |
|                                 |                      +--------+                            |
|                                 |                               |                            |
|                                 |      +------------------------v-------------------------+  |
|                                 |      | Enterprise BigQuery Datasets                     |  |
|                                 |      |                                                  |  |
|                                 +------+  [Dataset 1: Mock Enterprise (Row/Col Security)] |  |
|                                        |  [Dataset 2: Mock Public Reference Data]         |  |
|                                        +--------------------------------------------------+  |
+----------------------------------------------------------------------------------------------+
```

### Architectural Pillars:
1.  **Contextual Grounding**: The agent translates natural language queries using a semantic layer composed of system instructions, **Verified Queries (Golden Queries)**, and a **Custom Glossary** (defining custom corporate terms and synonyms).
2.  **Query Execution**: The query translation happens dynamically. The Gemini model converts the prompt into SQL/GQL, which is then dispatched to BigQuery.
3.  **State Management**:
    *   **Stateful Mode**: The service automatically maintains conversation history.
    *   **Stateless Mode**: The client application must preserve and pass the conversation history in the request payload.

---

## 4. Security Posture

A zero-trust security posture is vital for enterprise customers to prevent data leaks and unauthorized data access.

### A. Execution Under User Identity (Impersonation/Context Flow)
Unlike typical GenAI applications that use a single, over-privileged Service Account to fetch data, the BigQuery Conversational Analytics agent **runs the generated SQL queries under the end-user's credentials**.
*   **IAM Enforcement**: If User A does not have access to a specific BigQuery dataset, the query generated by the agent will fail with an access denied error.
*   **Row-Level Security (RLS) & Column-Level Security (CLS)**: Because the query runs as the user, any RLS filters (e.g., region-specific visibility) and CLS restrictions (e.g., masking PII columns) are natively enforced by BigQuery at execution time.

### B. Access Control (IAM Roles)
To enforce the principle of least privilege, assign the following roles:
*   **Agent Developers/CI-CD Service Account**: `roles/geminidataanalytics.dataAgentCreator` (allows creating and updating agents).
*   **End Users**: `roles/geminidataanalytics.dataAgentUser` (allows interacting with agents) and `roles/datacatalog.viewer` (allows discovering schema metadata of tables referenced by the agent).
*   **BigQuery Access**: Standard `roles/bigquery.jobUser` and `roles/bigquery.dataViewer` on the targeted datasets.

### C. Network & Boundary Security
*   **VPC Service Controls (VPC-SC)**: Place the BQ Datasets, the Conversational Analytics API, and the Gemini model execution environment inside a VPC-SC service perimeter to prevent exfiltration of sensitive training or query data.
*   **Data Residency**: The agent context and configuration can be pinned to specific regional locations (e.g., `us-central1`, `europe-west3`) to meet regulatory requirements.

---

## 5. Integration with Gemini Enterprise (GE)

For large enterprise customers, **Gemini Enterprise (GE)** refers to the suite of Gemini features integrated into Google Cloud and Google Workspace.

```mermaid
graph LR
    Agent[BigQuery Data Agent] -->|Publish| Vertex[Vertex AI Agent Engine]
    Vertex -->|Provision| GE[Gemini Enterprise Console]
    GE -->|Available In| Workspace[Google Workspace Side Panels / Looker / Console]
```

### Integration Steps:
1.  **Publishing to Vertex AI**: The BigQuery Conversational Agent is registered as an API endpoint, which can be linked to the **Vertex AI Agent Engine**.
2.  **Enterprise Provisioning**: Administrators register the published agent in the Gemini Enterprise Console. This makes the agent discoverable by specific user groups within the company.
3.  **Cross-Agent Orchestration (Agent-to-Agent / A2A)**: BigQuery Conversational Agents can act as specialized "skills" for other enterprise-wide orchestrator agents (e.g., routing specialized database requests to the Conversational Analytics agent).

---

## 6. CI/CD & Promotion Process

To manage the promotion of the agent across **Dev**, **UAT**, and **Prod** environments, we follow a configuration-driven pipeline.

### A. Environment Separation & Parameterization
Never hardcode environment-specific variables like project IDs, table references, and environment tags. We extract them into configuration files or environment variables.

#### 1. Configuration Model (`config.json`)
Create environment-specific configs (e.g., `config-dev.json`, `config-prod.json`).

```json
{
  "billing_project": "your-enterprise-billing-project-dev",
  "location": "us-central1",
  "data_agent_id": "conversational-analytics-agent-dev",
  "sources": [
    {
      "project_id": "your-enterprise-data-project-dev",
      "dataset_id": "mock_enterprise_dataset",
      "table_id": "mock_enterprise_table"
    },
    {
      "project_id": "bigquery-public-data",
      "dataset_id": "mock_public_dataset",
      "table_id": "mock_public_table"
    }
  ],
  "system_instruction": "You are a helpful data analyst assistant..."
}
```

### B. CI/CD Workflow (Using GitHub Actions / Cloud Build)
The deployment script is executed during the deployment stage of the pipeline to create or update the agent configuration.

```mermaid
sequenceDiagram
    participant Git as Git Repository
    participant Pipeline as CI/CD Runner (Cloud Build)
    participant BQCA as BigQuery Conversational Analytics API
    
    Git->>Pipeline: Push to main / release branch
    Pipeline->>Pipeline: Validate schema & unit test python script
    Pipeline->>Pipeline: Authenticate via GCP Workload Identity Federation
    Pipeline->>BQCA: Run create/update script with target environment config
    BQCA-->>Pipeline: Confirm Agent Update
```

#### Code Implementation: Dynamic Deployment Script (`deploy_agent.py`)

Here is how you refactor the script to run safely inside a CI/CD environment:

```python
import os
import json
import sys
from google.cloud import geminidataanalytics

def load_config(config_path):
    with open(config_path, 'r') as f:
        return json.load(f)

def deploy(config):
    client = geminidataanalytics.DataAgentServiceClient()
    location_path = f"projects/{config['billing_project']}/locations/{config['location']}"
    agent_name = f"{location_path}/dataAgents/{config['data_agent_id']}"

    # Build data source list
    table_references = []
    for source in config['sources']:
        ref = geminidataanalytics.BigQueryTableReference()
        ref.project_id = source['project_id']
        ref.dataset_id = source['dataset_id']
        ref.table_id = source['table_id']
        table_references.append(ref)

    datasource_references = geminidataanalytics.DatasourceReferences()
    datasource_references.bq.table_references = table_references

    published_context = geminidataanalytics.Context()
    published_context.system_instruction = config['system_instruction']
    published_context.datasource_references = datasource_references

    data_agent = geminidataanalytics.DataAgent()
    data_agent.data_analytics_agent.published_context = published_context
    data_agent.name = agent_name
    data_agent.description = f"Production BigQuery agent grounded on enterprise data sources."

    # Check if agent already exists (to perform update vs create)
    try:
        print(f"Checking if agent '{config['data_agent_id']}' exists...")
        client.get_data_agent(name=agent_name)
        exists = True
    except Exception:
        exists = False

    if exists:
        print("Agent exists. Performing update...")
        # Note: Update requests require an update mask.
        request = geminidataanalytics.UpdateDataAgentRequest(
            data_agent=data_agent,
            update_mask="data_analytics_agent.published_context"
        )
        response = client.update_data_agent(request=request)
        print("Agent updated successfully!")
    else:
        print("Agent does not exist. Creating new agent...")
        request = geminidataanalytics.CreateDataAgentRequest(
            parent=location_path,
            data_agent_id=config['data_agent_id'],
            data_agent=data_agent,
        )
        response = client.create_data_agent_sync(request=request)
        print("Agent created successfully!")

    print(response)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python deploy_agent.py <path_to_config.json>")
        sys.exit(1)
    
    config_file = sys.argv[1]
    config_data = load_config(config_file)
    deploy(config_data)
```

#### GitHub Actions Workflow Example (`.github/workflows/deploy.yml`)

```yaml
name: Promote Conversational Analytics Agent

on:
  push:
    branches:
      - main
      - uat
      - prod

permissions:
  contents: read
  id-token: write

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
    - name: Checkout Code
      uses: actions/checkout@v3

    - name: Set Environment Config
      run: |
        if [[ $GITHUB_REF == refs/heads/prod ]]; then
          echo "ENV=prod" >> $GITHUB_ENV
        elif [[ $GITHUB_REF == refs/heads/uat ]]; then
          echo "ENV=uat" >> $GITHUB_ENV
        else
          echo "ENV=dev" >> $GITHUB_ENV
        fi

    - name: Authenticate to GCP
      uses: google-github-actions/auth@v1
      with:
        workload_identity_provider: 'projects/YOUR_ADMIN_PROJECT/locations/global/workloadIdentityPools/github-pool/providers/github-provider'
        service_account: 'sa-ca-deployer@your-enterprise-billing-project-dev.iam.gserviceaccount.com'

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-node-version: '3.10'

    - name: Install Dependencies
      run: |
        pip install google-cloud-gemini-data-analytics

    - name: Deploy Agent to GCP
      run: |
        python deploy_agent.py configs/config-${{ env.ENV }}.json
```

---

## 7. Recommended Next Steps for Implementation

1.  **Context Enhancement**: Integrate a **Custom Glossary** to handle domain-specific corporate jargon and abbreviations.
2.  **Golden Queries (Verified Queries)**: Author and load 10-15 "Golden Queries" that capture how analysts typically query datasets.
3.  **Monitoring and Audit**: Configure **Cloud Logging** dashboards to track agent latency, token consumption, and the SQL generated by Gemini.
