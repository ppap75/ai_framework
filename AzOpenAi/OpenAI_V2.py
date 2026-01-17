import os
import json
from enum import Enum
from dataclasses import dataclass, asdict
from typing import Optional, List, Dict, Any, Union
from datetime import datetime

from dotenv import load_dotenv
from openai import AzureOpenAI
import dotenv
from common_lib import *

# These are default values, should be overridden by environment variables
az_openai_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "https://pp-ai-swed.openai.azure.com/")
az_openai_key = os.getenv("AZURE_OPENAI_API_KEY", "")


class AzureOpenAIModel(Enum):
    """Enumeration of available Azure OpenAI models"""
    GPT_35_TURBO = "gpt-35-turbo"
    GPT_35_TURBO_16K = "gpt-35-turbo-16k"
    GPT_4 = "gpt-4"
    GPT_4_32K = "gpt-4-32k"
    GPT_4_TURBO = "gpt-4-turbo"
    GPT_4O = "gpt-4o"
    GPT_4O_MINI = "gpt-4o-mini"
    GPT_41 = "gpt-4.1"
    GPT_41_MINI = "gpt-4.1-mini"


class AzureOpenAIClient:
    """Client for making calls to Azure OpenAI API using the official OpenAI library"""

    def __init__(self,
                 azure_endpoint: str,
                 api_key: str,
                 api_version: str = "2024-02-01"):
        """
        Initialize the Azure OpenAI client

        Args:
            azure_endpoint: Azure OpenAI endpoint URL
            api_key: API key for authentication
            api_version: API version to use
        """
        self.client = AzureOpenAI(
            azure_endpoint=azure_endpoint,
            api_key=api_key,
            api_version=api_version
        )
        self.azure_endpoint = azure_endpoint
        self.api_version = api_version

    @classmethod
    def from_env(cls) -> 'AzureOpenAIClient':
        """
        Create client from environment variables
        Expected env vars: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_API_VERSION
        """
        azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-01")

        if not azure_endpoint or not api_key:
            raise ValueError("Missing required environment variables: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY")

        return cls(azure_endpoint, api_key, api_version)

    def chat_completion(self,
                        user_prompt: str,
                        system_prompt: Optional[str] = None,
                        model: AzureOpenAIModel = AzureOpenAIModel.GPT_4O,
                        deployment_name: Optional[str] = None,
                        parameters: Optional[APIParameters] = None) -> APIResponse:
        """
        Make a chat completion request to Azure OpenAI

        Args:
            user_prompt: The user's message/prompt
            system_prompt: Optional system prompt to set context
            model: The model to use (from AzureOpenAIModel enum)
            deployment_name: Optional deployment name (if different from model name)
            parameters: API parameters (temperature, max_tokens, etc.)

        Returns:
            APIResponse object containing all request/response information
        """
        if parameters is None:
            parameters = APIParameters()

        # Use deployment name if provided, otherwise use model value
        deployment = deployment_name or model.value

        # Build messages array
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_prompt})

        # Build request parameters
        request_params = {
            "model": deployment,
            "messages": messages,
            "temperature": parameters.temperature,
            "top_p": parameters.top_p,
            "frequency_penalty": parameters.frequency_penalty,
            "presence_penalty": parameters.presence_penalty,
            "stream": parameters.stream
        }

        # Add optional parameters
        if parameters.max_tokens is not None:
            request_params["max_tokens"] = parameters.max_tokens
        if parameters.stop is not None:
            request_params["stop"] = parameters.stop
        if parameters.seed is not None:
            request_params["seed"] = parameters.seed
        if parameters.response_format is not None:
            request_params["response_format"] = parameters.response_format

        try:
            # Make the API call using the official OpenAI library
            response = self.client.chat.completions.create(**request_params)

            # Extract information from response
            choice = response.choices[0]
            usage = response.usage

            return APIResponse(
                user_prompt=user_prompt,
                system_prompt=system_prompt,
                response=choice.message.content,
                input_tokens=usage.prompt_tokens,
                output_tokens=usage.completion_tokens,
                total_tokens=usage.total_tokens,
                model=model.value,
                parameters=parameters,
                timestamp=datetime.now().isoformat(),
                request_id=response.id,
                finish_reason=choice.finish_reason
            )

        except Exception as e:
            raise Exception(f"Azure OpenAI API call failed: {str(e)}")

    def get_available_models(self) -> List[str]:
        """
        Get list of available models from Azure OpenAI
        Note: This may not work with all Azure OpenAI configurations
        """
        try:
            models = self.client.models.list()
            return [model.id for model in models.data]
        except Exception as e:
            print(f"Could not fetch models: {e}")
            return [model.value for model in AzureOpenAIModel]



# Example usage
def main():
    """Example usage of the Azure OpenAI client"""

    try:
        load_dotenv(".env")
        # Initialize client from environment variables
        client = AzureOpenAIClient.from_env()

        print("Available models:")
        models = client.get_available_models()
        for model in models[:10]:  # Show first 10
            print(f"  - {model}")

        # Example 1: Basic chat completion
        print("\n=== Example 1: Basic Chat ===")
        params = APIParameters(
            temperature=0.8,
            max_tokens=500,
            top_p=0.7,
            frequency_penalty=0.1,
            presence_penalty=0.1
        )

        response = client.chat_completion(
            user_prompt="Explain quantum computing in simple terms",
            system_prompt="You are a helpful AI assistant that explains complex topics clearly.",
            model=AzureOpenAIModel.GPT_41_MINI,
            parameters=params
        )

        print(f"Response Id: {response.request_id}")
        print(f"User Prompt: {response.user_prompt}")
        print(f"System Prompt: {response.system_prompt}")
        print(f"Model: {response.model}")
        print(f"Response: {response.response[:200]}...")
        print(f"Token Usage: {response.input_tokens} in, {response.output_tokens} out, {response.total_tokens} total")
        print(f"Temperature: {response.parameters.temperature}")


    except ValueError as e:
        print(f"Environment Error: {e}")
        print("Please set the required environment variables:")
        print("- AZURE_OPENAI_ENDPOINT")
        print("- AZURE_OPENAI_API_KEY")
        print("- AZURE_OPENAI_API_VERSION (optional)")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    # First, install the required package:
    # pip install openai

    main()