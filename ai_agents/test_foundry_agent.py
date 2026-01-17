"""
Test script for Azure AI Foundry Agent Service in project ai-lab-infra-proj
"""

import os
from dotenv import load_dotenv
from azure_foundry_agent import AzureAIAgent

# Load environment variables
load_dotenv()

# Get project connection string from environment
# Format: "endpoint;subscription_id;resource_group;project_name"
# Example: "https://ai-lab-us-east-foundry.services.ai.azure.com/api/projects/ai-lab-infra-proj;12345678-1234-1234-1234-123456789012;my-resource-group;ai-lab-infra-proj"
project_connection_string = os.getenv("AZURE_AI_PROJECT_CONNECTION_STRING")
api_key = os.getenv("AZURE_AI_PROJECT_API_KEY")  # Optional if using DefaultAzureCredential

if not project_connection_string:
    print("❌ Error: AZURE_AI_PROJECT_CONNECTION_STRING not set")
    print("\nPlease set your Azure AI Project connection string:")
    print("  1. Go to Azure AI Foundry portal")
    print("  2. Navigate to your project: ai-lab-infra-proj")
    print("  3. Go to Settings -> Project properties")
    print("  4. Copy the connection string")
    print("  5. Add to .env file: AZURE_AI_PROJECT_CONNECTION_STRING=<your_connection_string>")
    exit(1)

agent = None

try:
    # Initialize agent client
    print("Initializing Azure AI Foundry Agent client...")
    agent = AzureAIAgent(
        project_connection_string=project_connection_string,
        api_key=api_key
    )

    # Create agent with GPT-4o (or another available model)
    print("\nCreating agent...")
    agent.create_agent(
        model="gpt-4o",  # Change to your deployed model name
        name="Document Assistant",
        instructions="You are a helpful assistant that answers questions based on provided documents. When referencing information from documents, cite the source.",
        temperature=1.0,
        enable_file_search=True
    )

    # Add PDFs to knowledge base (optional)
    pdf_path = "document.pdf"
    if os.path.exists(pdf_path):
        print(f"\nUploading PDF: {pdf_path}")
        agent.add_pdfs_as_knowledge([pdf_path])
    else:
        print(f"\n⚠️  PDF not found: {pdf_path}")
        print("Continuing without PDF knowledge base...")
        print("You can still ask general questions to the agent.")

    # Chat with the agent
    print("\n" + "="*60)
    print("CHATTING WITH AGENT")
    print("="*60)

    # First question
    question1 = "What's in the document?" if os.path.exists(pdf_path) else "What is artificial intelligence?"
    print(f"\n👤 User: {question1}")
    response1, metadata1 = agent.chat(question1)

    print(f"\n🤖 Assistant: {response1}")
    print(f"\n📊 Metadata:")
    print(f"   Run ID: {metadata1['run_id']}")
    print(f"   Status: {metadata1['status']}")
    print(f"   Model: {metadata1['model']}")
    if metadata1['usage']:
        print(f"   Tokens: {metadata1['usage']['total_tokens']} total "
              f"({metadata1['usage']['prompt_tokens']} prompt, "
              f"{metadata1['usage']['completion_tokens']} completion)")

    # Follow-up question
    question2 = "Can you summarize the key points?" if os.path.exists(pdf_path) else "What are the main types of AI?"
    print(f"\n👤 User: {question2}")
    response2, metadata2 = agent.chat(question2)

    print(f"\n🤖 Assistant: {response2}")
    if metadata2['usage']:
        print(f"\n📊 Tokens used: {metadata2['usage']['total_tokens']}")

    print("\n" + "="*60)
    print("✅ Test completed successfully!")
    print("="*60)

except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

finally:
    # Clean up resources
    if agent:
        print("\n🧹 Cleaning up resources...")
        agent.delete_agent()
        print("✅ Done!")

