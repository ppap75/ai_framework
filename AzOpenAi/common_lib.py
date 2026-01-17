import os
import json
from enum import Enum
from dataclasses import dataclass, asdict
from typing import Optional, List, Dict, Any, Union
from datetime import datetime


@dataclass
class APIParameters:
    """Configuration parameters for the API call"""
    temperature: float = 0.7
    max_tokens: Optional[int] = None  # For GPT-4 and below
    max_completion_tokens: Optional[int] = None  # For GPT-5+
    top_p: float = 1.0
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0
    stop: Optional[Union[str, List[str]]] = None
    stream: bool = False
    seed: Optional[int] = None
    response_format: Optional[Dict[str, str]] = None
    reasoning_effort: Optional[str] = None  # For GPT-5+ models: "low", "medium", "high"


@dataclass
class APIResponse:
    """Structured response containing all requested information"""
    user_prompt: str
    system_prompt: Optional[str]
    response: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    model: str
    parameters: APIParameters
    timestamp: str
    request_id: Optional[str] = None
    finish_reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert response to dictionary"""
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        """Convert response to JSON string"""
        return json.dumps(self.to_dict(), indent=indent, default=str)

