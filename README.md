# AI Framework Workbench

A Python framework for AI model integration, orchestration, OCR, and PDF processing utilities.

## Project Structure

```
ai_framework_wb/
├── main.py                          # Main entry point
├── AzOpenAi/                        # Azure AI clients
│   ├── AzureOpenAI.py               # Azure OpenAI client with GPT-5.1 support (NEW)
│   ├── OpenAI_V2.py                 # Azure OpenAI client (Legacy)
│   ├── AzureClaude.py               # Azure Claude client
│   ├── common_lib.py                # Shared API classes
│   ├── response_storage.py          # Response storage utilities
│   └── mp_response_storage.py       # Multi-process response storage
├── OCR/                             # OCR services
│   └── AzureOCR_2.py                # Azure Document Intelligence OCR
├── OrchestrationLib/                # Orchestration framework
│   ├── orchestration_base_classes.py
│   ├── orchestration_job.py
│   ├── orchestration_monitor.py
│   ├── orchestration_worker.py
│   └── test_orchestration.py
└── utils/                           # Utility modules
    ├── pdfkit_converter.py          # HTML to PDF conversion
    └── PdfSplitter.py               # PDF splitting utilities
```

## Requirements

- Python 3.x
- pdfkit, PyPDF2
- azure-ai-formrecognizer, azure-ai-documentintelligence
- pandas
- openai (for Azure OpenAI)
- anthropic (for Azure Claude via AnthropicFoundry)
- python-dotenv
- wkhtmltopdf (required for pdfkit - install separately)

## Setup

1. Clone the repository
2. Create a virtual environment:
   ```
   python -m venv .venv
   ```
3. Activate the virtual environment:
   - Windows: `.venv\Scripts\activate`
   - Unix/MacOS: `source .venv/bin/activate`
4. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
   Or use the PowerShell script:
   ```
   .\install_all_deps.ps1
   ```

5. Configure environment variables:
   - Copy `.env.example` to `.env`
   - Fill in your Azure credentials:
     - Azure OpenAI endpoint and API key
     - Azure Claude endpoint and API key
     - Deployment names

## Usage

### Azure OpenAI Client (NEW)

**For GPT-5+ models (uses reasoning_effort and max_completion_tokens):**
```python
from AzOpenAi.AzureOpenAI import AzureOpenAIClient, AzureOpenAIModel, APIParameters

client = AzureOpenAIClient.from_env()
response = client.chat_completion(
    user_prompt="Your question here",
    system_prompt="You are a helpful assistant.",
    model=AzureOpenAIModel.GPT_51_CHAT,
    parameters=APIParameters(
        reasoning_effort="high",  # "low", "medium", "high"
        max_completion_tokens=1000  # GPT-5+ uses max_completion_tokens
    )
)
print(response.response)
```

**For GPT-4 models (uses temperature and max_tokens):**
```python
response = client.chat_completion(
    user_prompt="Your question here",
    system_prompt="You are a helpful assistant.",
    model=AzureOpenAIModel.GPT_4O,
    parameters=APIParameters(
        temperature=0.7,
        max_tokens=1000  # GPT-4 uses max_tokens
    )
)
print(response.response)
```

### Azure OpenAI Client (Legacy - OpenAI_V2)
```python
from AzOpenAi.OpenAI_V2 import AzureOpenAIClient, AzureOpenAIModel, APIParameters

client = AzureOpenAIClient.from_env()
response = client.chat_completion(
    user_prompt="Your question here",
    model=AzureOpenAIModel.GPT_4O,
    parameters=APIParameters(temperature=0.7, max_tokens=1000)
)
print(response.response)
```

### Azure Claude Client
```python
from AzOpenAi.AzureClaude import AzureClaudeClient, AzureClaudeModel, APIParameters

client = AzureClaudeClient.from_env()
response = client.chat_completion(
    user_prompt="Your question here",
    system_prompt="You are a helpful assistant.",
    model=AzureClaudeModel.CLAUDE_SONNET_4_5,
    parameters=APIParameters(temperature=0.7, max_tokens=1000)
)
print(response.response)
```

### Azure OCR
```python
from OCR.AzureOCR_2 import AzurePDFOCR

ocr = AzurePDFOCR(
    pdf_path="path/to/file.pdf",
    endpoint="your_endpoint",
    key="your_key"
)
ocr.run()
```

Run the main script:
```
python main.py
```

## Features

### Azure AI Clients
- **AzureOpenAI**: Modern client for Azure OpenAI models with GPT-5.1 support
  - GPT-5.1, GPT-5.1-mini
  - GPT-4.1, GPT-4.1-mini
  - GPT-4o, GPT-4o-mini
  - GPT-4, GPT-4-turbo, GPT-4-32k
  - GPT-3.5-turbo, GPT-3.5-turbo-16k
- **OpenAI_V2**: Legacy Azure OpenAI client
- **AzureClaude**: Client for Azure-deployed Claude models (Claude Sonnet 4.5, etc.)
- Unified API response format
- Support for system prompts, temperature control, and other parameters

### OCR Services
- **AzureOCR_2**: Azure Document Intelligence OCR for PDFs
  - Extract text lines and pages
  - Extract tables with polygon coordinates
  - Export results to JSON and pickle formats

### Orchestration Library
Framework for managing orchestrated jobs, workers, and monitoring.

### PDF Utilities
- **pdfkit_converter**: Convert HTML files to PDF format
- **PdfSplitter**: Split PDF files into smaller parts

## Git Initialization

To initialize the git repository, run:
```
.\init_git.ps1
```

## License

[Add your license here]

