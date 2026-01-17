import os
from azure_ai_agent import AzureAIAgent
from dotenv import load_dotenv

load_dotenv()

# Initialize with endpoint and API key from environment variables
endpoint = os.getenv("AZURE_AI_PROJECT_ENDPOINT")
api_key = os.getenv("AZURE_AI_PROJECT_API_KEY")

if not endpoint or not api_key:
    raise ValueError("AZURE_AI_PROJECT_ENDPOINT and AZURE_AI_PROJECT_API_KEY must be set in .env file")

agent = AzureAIAgent(
    endpoint=endpoint,
    api_key=api_key
)

try:
    # Create agent
    agent.create_agent(
        model="claude-sonnet-4.5",
        name="My Assistant",
        instructions="You are helpful.",
        temperature=1.0
    )

    # Add PDFs
    agent.add_pdfs_as_knowledge(["document.pdf"])

    # Chat
    response, _ = agent.chat("What's in the document?")
    print(response)

finally:
    agent.delete_agent()
