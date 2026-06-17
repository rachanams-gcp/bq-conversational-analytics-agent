import json
import os
import subprocess
import sys

def setup_demo(target_project_id):
    print(f"Starting demo setup for project: {target_project_id}...")

    # Define paths
    base_dir = "/Users/rachanams/Documents/CA"
    schema_path = os.path.join(base_dir, "configs/schema-xml_full_data.json")
    data_path = os.path.join(base_dir, "configs/xml_full_data.json")
    ndjson_path = os.path.join(base_dir, "configs/xml_full_data.ndjson")
    config_demo_path = os.path.join(base_dir, "configs/config-demo.json")

    # 1. Convert JSON to NDJSON
    print("Converting JSON data to Newline-Delimited JSON (NDJSON)...")
    try:
        with open(data_path, "r") as f:
            data = json.load(f)
        
        with open(ndjson_path, "w") as f:
            for record in data:
                f.write(json.dumps(record) + "\n")
        print("NDJSON file created successfully.")
    except Exception as e:
        print(f"Error during NDJSON conversion: {e}", file=sys.stderr)
        sys.exit(1)

    # 2. Create Dataset in target project
    print(f"Creating dataset 'raw_embase' in project '{target_project_id}'...")
    try:
        subprocess.run([
            "bq",
            f"--project_id={target_project_id}",
            "mk",
            "--dataset",
            "--location=US",
            "raw_embase"
        ], check=True)
        print("Dataset created successfully (or already exists).")
    except subprocess.CalledProcessError as e:
        print(f"Warning: dataset creation command returned non-zero (it might already exist): {e}")

    # 3. Create Table with schema
    print(f"Creating table 'xml_full_data' with schema in project '{target_project_id}'...")
    try:
        subprocess.run([
            "bq",
            f"--project_id={target_project_id}",
            "mk",
            "--table",
            f"--schema={schema_path}",
            "raw_embase.xml_full_data"
        ], check=True)
        print("Table created successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Warning: table creation command returned non-zero (it might already exist): {e}")

    # 4. Load NDJSON data into table
    print("Loading data into the table...")
    try:
        subprocess.run([
            "bq",
            f"--project_id={target_project_id}",
            "load",
            "--source_format=NEWLINE_DELIMITED_JSON",
            "raw_embase.xml_full_data",
            ndjson_path
        ], check=True)
        print("Data loaded successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Error loading data into table: {e}", file=sys.stderr)
        sys.exit(1)

    # 5. Create config-demo.json populated with target_project_id
    print("Creating config-demo.json configuration file...")
    demo_config = {
        "billing_project": target_project_id,
        "location": "global",
        "data_agent_id": "pso-ca-demo-v2-demo",
        "description": "Demo assistant to scientists, providing answers based on PMC open access and EMBASE datasets.",
        "system_instruction": "Corelate data from pmc_open_access_commercial.articles and raw_embase.xml_full_data to find relevant answers and state citations as sources.",
        "sources": [
            {
                "project_id": "bigquery-public-data",
                "dataset_id": "pmc_open_access_commercial",
                "table_id": "articles"
            },
            {
                "project_id": target_project_id,
                "dataset_id": "raw_embase",
                "table_id": "xml_full_data"
            }
        ]
    }

    try:
        with open(config_demo_path, "w") as f:
            json.dump(demo_config, f, indent=2)
        print(f"Created {config_demo_path} successfully.")
    except Exception as e:
        print(f"Error creating config-demo.json: {e}", file=sys.stderr)
        sys.exit(1)

    # 6. Deploy the Conversational Analytics Agent
    print("Deploying Conversational Analytics Agent...")
    try:
        subprocess.run([
            sys.executable,
            os.path.join(base_dir, "deploy_agent.py"),
            config_demo_path
        ], check=True)
        print("Demo Agent deployed successfully!")
    except subprocess.CalledProcessError as e:
        print(f"Error deploying agent: {e}", file=sys.stderr)
        sys.exit(1)

    print("\n--- Demo Setup Completed Successfully! ---")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python setup_demo.py <target_project_id>")
        sys.exit(1)
    
    target_project = sys.argv[1]
    setup_demo(target_project)
