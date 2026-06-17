import os
import json
import sys
from google.cloud import geminidataanalytics

def load_config(config_path):
    with open(config_path, 'r') as f:
        return json.load(f)

def generate_a2a_card(config):
    # Construct the A2A Agent Card JSON according to the specification
    a2a_card = {
        "protocolVersion": "0.3",
        "name": config['data_agent_id'],
        "description": config.get('description', 'Conversational Analytics Agent'),
        "url": f"https://geminidataanalytics.googleapis.com/v1alpha/projects/{config['billing_project']}/locations/{config['location']}/dataAgents/{config['data_agent_id']}",
        "version": "1.0.0",
        "capabilities": {},
        "skills": [
            {
                "id": "data-analysis",
                "name": "Data Analysis",
                "description": config.get('description', 'Conversational Analytics Agent'),
                "tags": ["data-analysis"]
            }
        ],
        "defaultInputModes": [
            "text/plain"
        ],
        "defaultOutputModes": [
            "text/plain"
        ]
    }
    return a2a_card

def deploy(config, config_path):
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
    data_agent.description = config.get('description', 'Conversational Analytics Agent')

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
        from google.protobuf import field_mask_pb2
        update_mask = field_mask_pb2.FieldMask(paths=["data_analytics_agent.published_context"])
        request = geminidataanalytics.UpdateDataAgentRequest(
            data_agent=data_agent,
            update_mask=update_mask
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

    print("\n--- Deployment Completed ---")
    
    # Generate and save A2A Agent Card JSON
    a2a_card = generate_a2a_card(config)
    card_json_str = json.dumps(a2a_card, indent=2)
    
    # Save to configs directory
    configs_dir = os.path.dirname(config_path) if os.path.dirname(config_path) else "configs"
    card_filename = f"a2a-card-{config['data_agent_id']}.json"
    card_filepath = os.path.join(configs_dir, card_filename)
    
    try:
        with open(card_filepath, "w") as f:
            f.write(card_json_str)
        print(f"A2A Agent Card saved to: {card_filepath}")
    except Exception as e:
        print(f"Warning: could not save A2A Agent Card file: {e}")

    # Display instructions for programmatic Gemini Enterprise Registration
    escaped_card_json = json.dumps(json.dumps(a2a_card)) # JSON string escaped for nesting in another JSON field
    print("\n======================================================================")
    print("PROGRAMMATIC GEMINI ENTERPRISE REGISTRATION")
    print("======================================================================")
    print("You can register this agent with Gemini Enterprise by running this CLI command:")
    print("\ncurl -X POST \\")
    print("  -H \"Authorization: Bearer $(gcloud auth print-access-token)\" \\")
    print("  -H \"Content-Type: application/json\" \\")
    print(f"  \"https://global-discoveryengine.googleapis.com/v1alpha/projects/{config['billing_project']}/locations/global/collections/default_collection/engines/<GEMINI_ENTERPRISE_APP_ID>/assistants/default_assistant/agents\" \\")
    print("  -d '{")
    print(f"    \"name\": \"{config['data_agent_id']}\",")
    print(f"    \"displayName\": \"{config['data_agent_id']}\",")
    print(f"    \"description\": \"{config.get('description', 'Conversational Analytics Agent')}\",")
    print("    \"a2aAgentDefinition\": {")
    print(f"      \"jsonAgentCard\": {escaped_card_json}")
    print("    }")
    print("  }'")
    print("\nReplace <GEMINI_ENTERPRISE_APP_ID> with your Gemini Enterprise App ID.")
    print("======================================================================\n")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python deploy_agent.py <path_to_config.json>")
        sys.exit(1)
    
    config_file = sys.argv[1]
    config_data = load_config(config_file)
    deploy(config_data, config_file)
