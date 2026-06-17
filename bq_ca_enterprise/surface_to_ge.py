import json
import sys
import requests
import google.auth
from google.auth.transport.requests import Request

def load_config(config_path):
    with open(config_path, 'r') as f:
        return json.load(f)

def generate_a2a_card(config):
    return {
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
        "defaultInputModes": ["text/plain"],
        "defaultOutputModes": ["text/plain"]
    }

def surface_to_ge(config):
    ge_app_id = config.get('ge_app_id')
    if not ge_app_id or ge_app_id == "<YOUR_GEMINI_ENTERPRISE_APP_ID>":
        print("Error: 'ge_app_id' must be set in config.json before surfacing to Gemini Enterprise.")
        sys.exit(1)

    print("Authenticating with Google Cloud...")
    credentials, _ = google.auth.default()
    credentials.refresh(Request())
    token = credentials.token

    url = f"https://global-discoveryengine.googleapis.com/v1alpha/projects/{config['billing_project']}/locations/global/collections/default_collection/engines/{ge_app_id}/assistants/default_assistant/agents"

    a2a_card = generate_a2a_card(config)
    escaped_card_json = json.dumps(a2a_card)

    payload = {
        "name": config['data_agent_id'],
        "displayName": config['data_agent_id'],
        "description": config.get('description', 'Conversational Analytics Agent'),
        "a2aAgentDefinition": {
            "jsonAgentCard": escaped_card_json
        }
    }

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    print(f"Surfacing agent '{config['data_agent_id']}' to Gemini Enterprise App '{ge_app_id}'...")
    response = requests.post(url, json=payload, headers=headers)
    
    if response.status_code in [200, 201]:
        print("\n--- Step 2: Successfully Surfaced Agent to Gemini Enterprise! ---")
        print(response.json())
    else:
        print(f"\nError surfacing agent to Gemini Enterprise. Status Code: {response.status_code}")
        print(response.text)
        sys.exit(1)

if __name__ == "__main__":
    config_file = sys.argv[1] if len(sys.argv) > 1 else "config.json"
    config_data = load_config(config_file)
    surface_to_ge(config_data)
