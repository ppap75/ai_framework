import os
from anthropic import AnthropicFoundry
from dotenv import load_dotenv

load_dotenv()

endpoint = os.getenv("AZURE_CLAUDE_ENDPOINT", "https://ai-lab-nl-sweden-foundry.services.ai.azure.com/anthropic/")
deployment_name = os.getenv("AZURE_CLAUDE_DEPLOYMENT", "claude-sonnet-4-5")
api_key = os.getenv("AZURE_CLAUDE_API_KEY")

if not api_key:
    raise ValueError("AZURE_CLAUDE_API_KEY not found in environment variables. Please set it in .env file")

client = AnthropicFoundry(
    api_key=api_key,
    base_url=endpoint
)

message = client.messages.create(
    model=deployment_name,
    messages=[
        {"role": "user", "content": "What is the capital of France?"}
    ],
    max_tokens=1024,
)

print(message.content)