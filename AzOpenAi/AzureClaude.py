import os
from enum import Enum
from typing import Optional, List, Dict
from datetime import datetime

from dotenv import load_dotenv
from anthropic import AnthropicFoundry
from common_lib import APIParameters, APIResponse


class AzureClaudeModel(Enum):
    """Enumeration of available Azure-deployed Claude models"""
    CLAUDE_SONNET_4_5 = "claude-sonnet-4-5"
    CLAUDE_SONNET_3_5 = "claude-sonnet-3-5"
    CLAUDE_OPUS_3 = "claude-opus-3"
    CLAUDE_HAIKU_3 = "claude-haiku-3"


class AzureClaudeClient:
    """Client for making calls to Azure-deployed Claude models via Azure AI Model Inference API"""

    def __init__(self,
                 azure_endpoint: str,
                 api_key: str,
                 deployment_name: str = "claude-sonnet-4-5"):
        """
        Initialize the Azure Claude client

        Args:
            azure_endpoint: Azure endpoint URL for Claude deployment
                           (e.g., "https://ai-lab-nl-sweden-foundry.services.ai.azure.com/anthropic/")
            api_key: API key for authentication
            deployment_name: Deployment name (default: "claude-sonnet-4-5")
        """
        self.azure_endpoint = azure_endpoint
        self.api_key = api_key
        self.deployment_name = deployment_name

        # Initialize AnthropicFoundry client
        self.client = AnthropicFoundry(
            api_key=api_key,
            base_url=azure_endpoint
        )

    @classmethod
    def from_env(cls) -> 'AzureClaudeClient':
        """
        Create client from environment variables
        Expected env vars: AZURE_CLAUDE_ENDPOINT, AZURE_CLAUDE_API_KEY, AZURE_CLAUDE_DEPLOYMENT
        """
        azure_endpoint = os.getenv("AZURE_CLAUDE_ENDPOINT")
        api_key = os.getenv("AZURE_CLAUDE_API_KEY")
        deployment_name = os.getenv("AZURE_CLAUDE_DEPLOYMENT")

        if not azure_endpoint or not api_key:
            raise ValueError("Missing required environment variables: AZURE_CLAUDE_ENDPOINT, AZURE_CLAUDE_API_KEY")

        return cls(azure_endpoint, api_key, deployment_name)

    def chat_completion(self,
                        user_prompt: str,
                        system_prompt: Optional[str] = None,
                        model: AzureClaudeModel = AzureClaudeModel.CLAUDE_SONNET_4_5,
                        parameters: Optional[APIParameters] = None) -> APIResponse:
        """
        Make a chat completion request to Azure-deployed Claude model

        Args:
            user_prompt: The user's message/prompt
            system_prompt: Optional system prompt to set context
            model: The model to use (from AzureClaudeModel enum)
            parameters: API parameters (temperature, max_tokens, etc.)

        Returns:
            APIResponse object containing all request/response information
        """
        if parameters is None:
            parameters = APIParameters()

        # Build messages list in Anthropic format
        messages = [{"role": "user", "content": user_prompt}]

        # Build request parameters
        # Claude doesn't allow both temperature and top_p
        request_params = {
            "model": self.deployment_name,
            "messages": messages,
            "max_tokens": parameters.max_tokens or 1024,
        }

        # Only add temperature (preferred) or top_p, not both
        if parameters.temperature != 0.7:
            request_params["temperature"] = parameters.temperature
        elif parameters.top_p != 1.0:
            request_params["top_p"] = parameters.top_p
        else:
            request_params["temperature"] = parameters.temperature

        # Add system prompt if provided
        if system_prompt:
            request_params["system"] = system_prompt

        # Add optional stop sequences
        if parameters.stop is not None:
            stop_sequences = parameters.stop if isinstance(parameters.stop, list) else [parameters.stop]
            request_params["stop_sequences"] = stop_sequences

        try:
            # Make the API call using AnthropicFoundry
            response = self.client.messages.create(**request_params)

            # Extract information from response
            content = response.content[0].text if response.content else ""

            # Calculate token usage
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            total_tokens = input_tokens + output_tokens

            return APIResponse(
                user_prompt=user_prompt,
                system_prompt=system_prompt,
                response=content,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                model=self.deployment_name,
                parameters=parameters,
                timestamp=datetime.now().isoformat(),
                request_id=response.id,
                finish_reason=response.stop_reason
            )

        except Exception as e:
            raise Exception(f"Azure Claude API call failed: {str(e)}")

    def multi_turn_conversation(self,
                                 messages: List[Dict[str, str]],
                                 system_prompt: Optional[str] = None,
                                 model: AzureClaudeModel = AzureClaudeModel.CLAUDE_SONNET_4_5,
                                 parameters: Optional[APIParameters] = None) -> APIResponse:
        """
        Make a multi-turn conversation request to Azure-deployed Claude model

        Args:
            messages: List of message dictionaries with 'role' and 'content' keys
            system_prompt: Optional system prompt to set context
            model: The model to use (from AzureClaudeModel enum)
            parameters: API parameters (temperature, max_tokens, etc.)

        Returns:
            APIResponse object containing all request/response information
        """
        if parameters is None:
            parameters = APIParameters()

        # Build request parameters
        # Claude doesn't allow both temperature and top_p
        request_params = {
            "model": self.deployment_name,
            "messages": messages,
            "max_tokens": parameters.max_tokens or 1024,
        }

        # Only add temperature (preferred) or top_p, not both
        if parameters.temperature != 0.7:
            request_params["temperature"] = parameters.temperature
        elif parameters.top_p != 1.0:
            request_params["top_p"] = parameters.top_p
        else:
            request_params["temperature"] = parameters.temperature

        # Add system prompt if provided
        if system_prompt:
            request_params["system"] = system_prompt

        # Add optional stop sequences
        if parameters.stop is not None:
            stop_sequences = parameters.stop if isinstance(parameters.stop, list) else [parameters.stop]
            request_params["stop_sequences"] = stop_sequences

        try:
            # Make the API call
            response = self.client.messages.create(**request_params)

            # Extract information from response
            content = response.content[0].text if response.content else ""

            # Calculate token usage
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            total_tokens = input_tokens + output_tokens

            # Get the last user message for the response object
            last_user_message = next((m['content'] for m in reversed(messages) if m['role'] == 'user'), "")

            return APIResponse(
                user_prompt=last_user_message,
                system_prompt=system_prompt,
                response=content,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                model=self.deployment_name,
                parameters=parameters,
                timestamp=datetime.now().isoformat(),
                request_id=response.id,
                finish_reason=response.stop_reason
            )

        except Exception as e:
            raise Exception(f"Azure Claude API call failed: {str(e)}")


# Example usage
def main():
    """Example usage of the Azure Claude client"""

    try:
        load_dotenv(".env")

        # Initialize client from environment variables
        client = AzureClaudeClient.from_env()

        # Example 1: Basic chat completion
        print("\n=== Example 1: Basic Chat ===")
        params = APIParameters(
            temperature=0.7,
            max_tokens=1000
            # Note: Claude doesn't allow both temperature and top_p
            # Use only one: temperature (preferred) OR top_p
        )

        response = client.chat_completion(
            user_prompt="Explain quantum computing in simple terms",
            system_prompt="You are a helpful AI assistant that explains complex topics clearly.",
            model=AzureClaudeModel.CLAUDE_SONNET_4_5,
            parameters=params
        )

        print(f"Response Id: {response.request_id}")
        print(f"User Prompt: {response.user_prompt}")
        print(f"System Prompt: {response.system_prompt}")
        print(f"Model: {response.model}")
        print(f"Response: {response.response[:200]}...")
        print(f"Token Usage: {response.input_tokens} in, {response.output_tokens} out, {response.total_tokens} total")
        print(f"Temperature: {response.parameters.temperature}")

        # Example 2: Multi-turn conversation
        print("\n=== Example 2: Multi-turn Conversation ===")
        messages = [
            {"role": "user", "content": "What is machine learning?"},
            {"role": "assistant", "content": "Machine learning is a subset of artificial intelligence..."},
            {"role": "user", "content": "Can you give me an example?"}
        ]

        response2 = client.multi_turn_conversation(
            messages=messages,
            system_prompt="You are a knowledgeable AI tutor.",
            model=AzureClaudeModel.CLAUDE_SONNET_4_5,
            parameters=params
        )

        print(f"Response: {response2.response[:200]}...")
        print(f"Token Usage: {response2.input_tokens} in, {response2.output_tokens} out")

    except ValueError as e:
        print(f"Environment Error: {e}")
        print("Please set the required environment variables:")
        print("- AZURE_CLAUDE_ENDPOINT")
        print("- AZURE_CLAUDE_API_KEY")
        print("- AZURE_CLAUDE_DEPLOYMENT (optional, defaults to 'proj_default')")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    # First, install the required packages:
    # pip install anthropic python-dotenv

    main()

