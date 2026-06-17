import json
import sys
from google.cloud import geminidataanalytics
from google.protobuf import field_mask_pb2

def load_config(config_path):
    with open(config_path, 'r') as f:
        return json.load(f)

def deploy_ca_agent(config):
    client = geminidataanalytics.DataAgentServiceClient()
    location_path = f"projects/{config['billing_project']}/locations/{config['location']}"
    agent_name = f"{location_path}/dataAgents/{config['data_agent_id']}"

    # 1. Build BigQuery Table References
    table_references = []
    for source in config.get('sources', []):
        ref = geminidataanalytics.BigQueryTableReference()
        ref.project_id = source['project_id']
        ref.dataset_id = source['dataset_id']
        ref.table_id = source['table_id']
        table_references.append(ref)

    datasource_references = geminidataanalytics.DatasourceReferences()
    datasource_references.bq.table_references = table_references

    # 2. Build Example Queries (Sample Questions)
    example_queries = []
    for sq in config.get('sample_questions', []):
        eq = geminidataanalytics.ExampleQuery()
        eq.natural_language_question = sq.get('question', '')
        if sq.get('sql'):
            eq.sql_query = sq['sql']
        example_queries.append(eq)

    # 3. Configure Published Context
    published_context = geminidataanalytics.Context()
    published_context.system_instruction = config.get('system_instruction', '')
    published_context.datasource_references = datasource_references
    published_context.example_queries = example_queries

    data_agent = geminidataanalytics.DataAgent()
    data_agent.data_analytics_agent.published_context = published_context
    data_agent.name = agent_name
    data_agent.description = config.get('description', 'Conversational Analytics Agent')

    # 4. Check if Agent Exists to Update or Create
    exists = False
    try:
        print(f"Checking if CA agent '{config['data_agent_id']}' exists...")
        client.get_data_agent(name=agent_name)
        exists = True
    except Exception:
        exists = False

    if exists:
        print("CA Agent exists. Updating context and sample questions...")
        update_mask = field_mask_pb2.FieldMask(paths=["data_analytics_agent.published_context"])
        request = geminidataanalytics.UpdateDataAgentRequest(
            data_agent=data_agent,
            update_mask=update_mask
        )
        response = client.update_data_agent(request=request)
        print("CA Agent updated successfully!")
    else:
        print("CA Agent does not exist. Creating new agent with sample questions...")
        request = geminidataanalytics.CreateDataAgentRequest(
            parent=location_path,
            data_agent_id=config['data_agent_id'],
            data_agent=data_agent,
        )
        response = client.create_data_agent_sync(request=request)
        print("CA Agent created successfully!")

    print("\n--- Step 1: CA Agent Setup Completed ---")
    print(response)

if __name__ == "__main__":
    config_file = sys.argv[1] if len(sys.argv) > 1 else "config.json"
    config_data = load_config(config_file)
    deploy_ca_agent(config_data)
