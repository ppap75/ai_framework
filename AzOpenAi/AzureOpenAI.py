import os
from enum import Enum
from typing import Optional, List, Dict
from datetime import datetime

from dotenv import load_dotenv
from openai import AzureOpenAI
from common_lib import APIParameters, APIResponse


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
    GPT_51_CHAT = "gpt-5.1-chat"
    GPT_51_MINI = "gpt-5.1-mini"


class AzureOpenAIClient:
    """Client for making calls to Azure-deployed OpenAI models"""

    def __init__(self,
                 azure_endpoint: str,
                 api_key: str,
                 api_version: str = "2024-12-01-preview",
                 deployment_name: Optional[str] = None):
        """
        Initialize the Azure OpenAI client

        Args:
            azure_endpoint: Azure OpenAI endpoint URL
                           (e.g., "https://pp-ai-swed.openai.azure.com/")
            api_key: API key for authentication
            api_version: API version (default: "2024-02-01")
            deployment_name: Optional deployment name if different from model name
        """
        self.azure_endpoint = azure_endpoint
        self.api_key = api_key
        self.api_version = api_version
        self.deployment_name = deployment_name

        # Initialize Azure OpenAI client
        self.client = AzureOpenAI(
            azure_endpoint=azure_endpoint,
            api_key=api_key,
            api_version=api_version
        )

    @classmethod
    def from_env(cls) -> 'AzureOpenAIClient':
        """
        Create client from environment variables
        Expected env vars: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_API_VERSION, AZURE_OPENAI_DEPLOYMENT
        """
        azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
        deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT")

        if not azure_endpoint or not api_key:
            raise ValueError("Missing required environment variables: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY")

        return cls(azure_endpoint, api_key, api_version, deployment_name)

    def chat_completion(self,
                        user_prompt: str,
                        system_prompt: Optional[str] = None,
                        model: AzureOpenAIModel = AzureOpenAIModel.GPT_51_CHAT,
                        deployment_name: Optional[str] = None,
                        parameters: Optional[APIParameters] = None) -> APIResponse:
        """
        Make a chat completion request to Azure-deployed OpenAI model

        Args:
            user_prompt: The user's message/prompt
            system_prompt: Optional system prompt to set context
            model: The model to use (from AzureOpenAIModel enum)
            deployment_name: Optional deployment name (overrides model name)
            parameters: API parameters (temperature, max_tokens, etc.)

        Returns:
            APIResponse object containing all request/response information
        """
        if parameters is None:
            parameters = APIParameters()

        # Determine deployment name: parameter > instance variable > model value
        deployment = deployment_name or self.deployment_name or model.value

        # Build messages list
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_prompt})

        # Determine if this is a GPT-5+ model (uses reasoningEffort instead of temperature)
        is_gpt5_plus = model.value.startswith("gpt-5")

        # Build request parameters
        request_params = {
            "model": deployment,
            "messages": messages,
            "stream": parameters.stream
        }

        # GPT-5+ models use reasoningEffort and max_completion_tokens
        if is_gpt5_plus:
            if parameters.reasoning_effort is not None:
                request_params["reasoning_effort"] = parameters.reasoning_effort
            else:
                request_params["reasoning_effort"] = "medium"  # Default for GPT-5+
            # GPT-5+ uses max_completion_tokens
            if parameters.max_completion_tokens is not None:
                request_params["max_completion_tokens"] = parameters.max_completion_tokens
        else:
            # GPT-4 and below use temperature and top_p
            request_params["temperature"] = parameters.temperature
            request_params["top_p"] = parameters.top_p
            request_params["frequency_penalty"] = parameters.frequency_penalty
            request_params["presence_penalty"] = parameters.presence_penalty
            # GPT-4 and below use max_tokens
            if parameters.max_tokens is not None:
                request_params["max_tokens"] = parameters.max_tokens

        # Add optional parameters (common to all models)
        if parameters.stop is not None:
            request_params["stop"] = parameters.stop
        if parameters.seed is not None:
            request_params["seed"] = parameters.seed
        if parameters.response_format is not None:
            request_params["response_format"] = parameters.response_format

        try:
            # Make the API call using Azure OpenAI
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
                model=deployment,
                parameters=parameters,
                timestamp=datetime.now().isoformat(),
                request_id=response.id,
                finish_reason=choice.finish_reason
            )

        except Exception as e:
            raise Exception(f"Azure OpenAI API call failed: {str(e)}")

    def multi_turn_conversation(self,
                                 messages: List[Dict[str, str]],
                                 system_prompt: Optional[str] = None,
                                 model: AzureOpenAIModel = AzureOpenAIModel.GPT_51_CHAT,
                                 deployment_name: Optional[str] = None,
                                 parameters: Optional[APIParameters] = None) -> APIResponse:
        """
        Make a multi-turn conversation request to Azure-deployed OpenAI model

        Args:
            messages: List of message dictionaries with 'role' and 'content' keys
            system_prompt: Optional system prompt to set context
            model: The model to use (from AzureOpenAIModel enum)
            deployment_name: Optional deployment name (overrides model name)
            parameters: API parameters (temperature, max_tokens, etc.)

        Returns:
            APIResponse object containing all request/response information
        """
        if parameters is None:
            parameters = APIParameters()

        # Determine deployment name
        deployment = deployment_name or self.deployment_name or model.value

        # Build messages list
        message_list = []
        if system_prompt:
            message_list.append({"role": "system", "content": system_prompt})
        message_list.extend(messages)

        # Determine if this is a GPT-5+ model (uses reasoningEffort instead of temperature)
        is_gpt5_plus = model.value.startswith("gpt-5")

        # Build request parameters
        request_params = {
            "model": deployment,
            "messages": message_list,
            "stream": parameters.stream
        }

        # GPT-5+ models use reasoningEffort and max_completion_tokens
        if is_gpt5_plus:
            if parameters.reasoning_effort is not None:
                request_params["reasoning_effort"] = parameters.reasoning_effort
            else:
                request_params["reasoning_effort"] = "medium"  # Default for GPT-5+
            # GPT-5+ uses max_completion_tokens
            if parameters.max_completion_tokens is not None:
                request_params["max_completion_tokens"] = parameters.max_completion_tokens
        else:
            # GPT-4 and below use temperature and top_p
            request_params["temperature"] = parameters.temperature
            request_params["top_p"] = parameters.top_p
            request_params["frequency_penalty"] = parameters.frequency_penalty
            request_params["presence_penalty"] = parameters.presence_penalty
            # GPT-4 and below use max_tokens
            if parameters.max_tokens is not None:
                request_params["max_tokens"] = parameters.max_tokens

        # Add optional parameters (common to all models)
        if parameters.stop is not None:
            request_params["stop"] = parameters.stop
        if parameters.seed is not None:
            request_params["seed"] = parameters.seed
        if parameters.response_format is not None:
            request_params["response_format"] = parameters.response_format

        try:
            # Make the API call
            response = self.client.chat.completions.create(**request_params)

            # Extract information from response
            choice = response.choices[0]
            usage = response.usage

            # Get the last user message for the response object
            last_user_message = next((m['content'] for m in reversed(messages) if m['role'] == 'user'), "")

            return APIResponse(
                user_prompt=last_user_message,
                system_prompt=system_prompt,
                response=choice.message.content,
                input_tokens=usage.prompt_tokens,
                output_tokens=usage.completion_tokens,
                total_tokens=usage.total_tokens,
                model=deployment,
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

        # print("Available models:")
        # models = client.get_available_models()
        # for model in models[:10]:  # Show first 10
        #     print(f"  - {model}")

        # Example 1: Basic chat completion with GPT-5.1
        print("\n=== Example 1: Basic Chat with GPT-5.1 ===")
        params_gpt5 = APIParameters(
            reasoning_effort="low",  # GPT-5+ uses reasoningEffort: "low", "medium", "high"
            max_completion_tokens=1000  # GPT-5+ uses max_completion_tokens instead of max_tokens
        )

        response = client.chat_completion(
            user_prompt="Explain quantum computing in simple terms",
            system_prompt="You are a helpful AI assistant that explains complex topics clearly.",
            model=AzureOpenAIModel.GPT_51_CHAT,
            parameters=params_gpt5
        )

        print(f"Response Id: {response.request_id}")
        print(f"User Prompt: {response.user_prompt}")
        print(f"System Prompt: {response.system_prompt}")
        print(f"Model: {response.model}")
        print(f"Response: {response.response[:200]}...")
        print(f"Token Usage: {response.input_tokens} in, {response.output_tokens} out, {response.total_tokens} total")
        print(f"Reasoning Effort: {response.parameters.reasoning_effort}")

        # Example 2: Multi-turn conversation with GPT-5.1
        print("\n=== Example 2: Multi-turn Conversation ===")
        messages = [
            {"role": "user", "content": "What is machine learning?"},
            {"role": "assistant", "content": "Machine learning is a subset of artificial intelligence..."},
            {"role": "user", "content": "Can you give me an example?"}
        ]

        response2 = client.multi_turn_conversation(
            messages=messages,
            system_prompt="You are a knowledgeable AI tutor.",
            model=AzureOpenAIModel.GPT_51_CHAT,
            parameters=params_gpt5
        )

        print(f"Response: {response2.response[:200]}...")
        print(f"Token Usage: {response2.input_tokens} in, {response2.output_tokens} out")

        # # Example 3: Using GPT-5.1-mini
        # print("\n=== Example 3: GPT-5.1-mini ===")
        # response3 = client.chat_completion(
        #     user_prompt="What's 2+2?",
        #     model=AzureOpenAIModel.GPT_51_MINI,
        #     parameters=APIParameters(reasoning_effort="low", max_tokens=100)
        # )
        # print(f"Response: {response3.response}")
        #
        # # Example 4: Using GPT-4o (uses temperature instead of reasoningEffort)
        # print("\n=== Example 4: GPT-4o (with temperature) ===")
        # params_gpt4 = APIParameters(
        #     temperature=0.5,
        #     top_p=0.9,
        #     max_tokens=200
        # )
        # response4 = client.chat_completion(
        #     user_prompt="Summarize the benefits of cloud computing in 3 bullet points",
        #     model=AzureOpenAIModel.GPT_4O,
        #     parameters=params_gpt4
        # )
        # print(f"Response: {response4.response}")

    except ValueError as e:
        print(f"Environment Error: {e}")
        print("Please set the required environment variables:")
        print("- AZURE_OPENAI_ENDPOINT")
        print("- AZURE_OPENAI_API_KEY")
        print("- AZURE_OPENAI_API_VERSION (optional, defaults to '2024-02-01')")
        print("- AZURE_OPENAI_DEPLOYMENT (optional)")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    # First, install the required packages:
    # pip install openai python-dotenv

    main()
