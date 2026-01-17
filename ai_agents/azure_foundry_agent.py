"""
Azure AI Foundry Agent

This module demonstrates how to use Azure AI Agents with document search capabilities.

Setup:
1. Create a service principal:
   az ad sp create-for-rbac --name ai-foundry-agent-sp --role Contributor --scopes /subscriptions/<your-subscription-id>

2. Set environment variables:
   export AZURE_CLIENT_ID="<your-client-id>"
   export AZURE_CLIENT_SECRET="<your-client-secret>"
   export AZURE_TENANT_ID="<your-tenant-id>"
   export AZURE_AI_PROJECT_ENDPOINT="<your-project-endpoint>"
   export AZURE_AI_PROJECT_API_KEY="<your-api-key>"

Or create a .env file with the above variables.
"""
from azure.ai.agents import AgentsClient
from azure.identity import AzureCliCredential
import os

from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("AZURE_AI_PROJECT_API_KEY")
MODEL_NAME = "gpt-4o-mini"  # or "gpt-4", "gpt-35-turbo"
DOCUMENT_PATH = "sbf-financial-report-202419c785c0-5658-47a1-80ec-ff1fb9e125b4.pdf"
PROJECT_URL="https://ai-lab-us-east-foundry.services.ai.azure.com/api/projects/ai-lab-infra-proj"

# Initialize AgentsClient (not AIProjectClient!)
client = AgentsClient(
    endpoint=PROJECT_URL,
    credential=AzureCliCredential()
)

agent_id = None
vector_store_id = None
uploaded_file_ids = []

try:
    # create vector store
    vector_store = client.vector_stores.create(name="tmp-vs")
    vector_store_id = vector_store.id

    # upload file
    with open(DOCUMENT_PATH, "rb") as f:
        uploaded = client.files.upload(
            content=f.read(),
            filename=DOCUMENT_PATH
        )

    # attach to vector store
    client.vector_stores.files.create(
        vector_store_id=vector_store_id,
        file_id=uploaded.id
    )

    # create agent
    agent = client.agents.create(
        name="EphemeralAgent",
        model="gpt-4.1-mini",
        instructions="Use documents only.",
        tools=[{
            "type": "file_search",
            "vector_store_ids": [vector_store_id]
        }]
    )
    agent_id = agent.id

    # query
    thread = client.threads.create()
    client.messages.create(
        thread_id=thread.id,
        role="user",
        content="Summarize the document."
    )
    client.runs.create_and_poll(
        thread_id=thread.id,
        agent_id=agent_id
    )

finally:
    if agent_id:
        client.agents.delete(agent_id)
    if vector_store_id:
        client.vector_stores.delete(vector_store_id)
    for fid in uploaded_file_ids:
        client.files.delete(fid)
