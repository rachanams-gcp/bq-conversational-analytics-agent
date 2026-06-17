from google.cloud import geminidataanalytics

# =====================================================================
# Configuration
# =====================================================================
BILLING_PROJECT = "prj-psopfizer-data"
LOCATION = "global"
DATA_AGENT_ID = "pso-pfizer-ca-demo-v2"

# Data Source 1: User Data
BQ_PROJECT_ID_1 = "prj-psopfizer-data"
BQ_DATASET_ID_1 = "raw_embase"
BQ_TABLE_ID_1 = "xml_full_data"

# Data Source 2: Public Data
BQ_PROJECT_ID_2 = "bigquery-public-data"
BQ_DATASET_ID_2 = "pmc_open_access_commercial"
BQ_TABLE_ID_2 = "articles"

# System instructions to guide the agent's behavior
SYSTEM_INSTRUCTION = (
    "You are an assistant to scientists and should provide answers based of the sources and articles provided to you. "
    "Corelate data from pmc_open_access_commercial.articles and raw_embase.xml_full_data to find relevant answers and state citations as source."
)
# =====================================================================

def create_conversational_agent():
    print("Initializing DataAgentServiceClient...")
    client = geminidataanalytics.DataAgentServiceClient()

    # 1. Define the BigQuery data source references
    print("Configuring BigQuery data sources...")
    
    # Source 1: raw_embase.xml_full_data
    bq_ref_1 = geminidataanalytics.BigQueryTableReference()
    bq_ref_1.project_id = BQ_PROJECT_ID_1
    bq_ref_1.dataset_id = BQ_DATASET_ID_1
    bq_ref_1.table_id = BQ_TABLE_ID_1
    
    # Source 2: pmc_open_access_commercial.articles
    bq_ref_2 = geminidataanalytics.BigQueryTableReference()
    bq_ref_2.project_id = BQ_PROJECT_ID_2
    bq_ref_2.dataset_id = BQ_DATASET_ID_2
    bq_ref_2.table_id = BQ_TABLE_ID_2

    datasource_references = geminidataanalytics.DatasourceReferences()
    datasource_references.bq.table_references = [bq_ref_1, bq_ref_2]

    # 2. Set up context for the agent (Stateful mode)
    print("Setting up published context...")
    published_context = geminidataanalytics.Context()
    published_context.system_instruction = SYSTEM_INSTRUCTION
    published_context.datasource_references = datasource_references

    # 3. Create the Data Agent object
    print("Creating DataAgent object...")
    data_agent = geminidataanalytics.DataAgent()
    data_agent.data_analytics_agent.published_context = published_context
    data_agent.name = f"projects/{BILLING_PROJECT}/locations/{LOCATION}/dataAgents/{DATA_AGENT_ID}"
    data_agent.description = "You are an assistant to scientists and should provide answers based of the sources and articles provided to you."

    # 4. Construct the request
    request = geminidataanalytics.CreateDataAgentRequest(
        parent=f"projects/{BILLING_PROJECT}/locations/{LOCATION}",
        data_agent_id=DATA_AGENT_ID,
        data_agent=data_agent,
    )

    # 5. Make the request
    try:
        print(f"Sending request to create agent '{DATA_AGENT_ID}'...")
        response = client.create_data_agent_sync(request=request)
        print("\n--- Data Agent Created Successfully! ---")
        print(response)
    except Exception as e:
        print(f"\nError creating Data Agent: {e}")
        print("Please verify that:")
        print("1. The Conversational Analytics API is enabled in your project.")
        print("2. You have the necessary IAM roles.")
        print("3. The project ID and BigQuery details are correct and accessible.")

if __name__ == "__main__":
    create_conversational_agent()
