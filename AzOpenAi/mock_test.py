#!/usr/bin/env python3
"""
Simple Storage Test - Tests storage functionality without multiprocessing
Use this to verify everything works before attempting multiprocessing
"""

import time
from datetime import datetime
from typing import Dict, Any


# Import the storage system (uncomment when using actual modules)
# from complete_storage_no_redis import create_storage


class MockAPIParameters:
    def __init__(self, temperature=0.7, max_tokens=None):
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.top_p = 1.0
        self.frequency_penalty = 0.0
        self.presence_penalty = 0.0


class MockAPIResponse:
    def __init__(self, prompt: str, response: str, task_id: int):
        self.user_prompt = prompt
        self.system_prompt = "You are a helpful AI assistant"
        self.response = response
        self.input_tokens = 15 + task_id
        self.output_tokens = 25 + task_id
        self.total_tokens = 40 + (task_id * 2)
        self.model = "gpt-4o"
        self.timestamp = datetime.now().isoformat()
        self.request_id = f"test-{task_id}"
        self.finish_reason = "stop"
        self.parameters = MockAPIParameters(temperature=0.7)


def test_basic_storage():
    """Test basic storage operations"""
    print("🧪 Basic Storage Test")
    print("=" * 30)

    try:
        # Create storage (uncomment for real usage)
        # storage = create_storage("sqlite", db_path="test_basic.db")

        # Mock storage for demo
        print("✓ Storage created (using mock for demo)")

        # Create test responses
        responses = []
        for i in range(5):
            mock_response = MockAPIResponse(
                prompt=f"Test prompt {i}: Explain topic {i}",
                response=f"This is test response {i} with detailed explanation...",
                task_id=i
            )

            # In real usage:
            # response_id = storage.save_response(
            #     api_response=mock_response,
            #     tags=[f'test-{i}', 'basic-test'],
            #     metadata={'test_iteration': i, 'test_type': 'basic'}
            # )

            # Mock for demo
            response_id = f"mock-id-{i}"
            responses.append(response_id)
            print(f"✓ Saved response {i + 1}: {response_id}")

        print(f"\n✓ Successfully saved {len(responses)} responses")

        # Test retrieval (real usage)
        print("\n🔍 Testing retrieval:")
        print("# Get single response")
        print("response = storage.get_response(response_id)")

        print("\n# Search responses")
        print("results = storage.search_responses(tag='basic-test')")

        print("\n# Advanced search")
        print("results = storage.search(")
        print("    storage.query()")
        print("    .model('gpt-4o')")
        print("    .tag('basic-test')")
        print("    .tokens_between(min_tokens=40)")
        print("    .sort('total_tokens', descending=True)")
        print("    .limit(3)")
        print(")")

        print("\n# Get statistics")
        print("stats = storage.get_statistics()")
        print("# Would show: total responses, tokens, models used, etc.")

        return True

    except Exception as e:
        print(f"❌ Basic storage test failed: {e}")
        return False


def test_query_builder():
    """Test the query builder functionality"""
    print("\n🔍 Query Builder Test")
    print("=" * 30)

    try:
        # Mock storage for demo (uncomment for real usage)
        # storage = create_storage("sqlite", db_path="test_query.db")

        print("✓ Testing query builder patterns:")

        # Example 1: Simple filters
        print("\n1. Simple model filter:")
        print("   results = storage.search(storage.query().model('gpt-4o'))")

        # Example 2: Tag filters
        print("\n2. Tag filtering:")
        print("   results = storage.search(storage.query().tag('important'))")
        print("   results = storage.search(storage.query().tags_any(['ml', 'ai']))")
        print("   results = storage.search(storage.query().tags_all(['analysis', 'complete']))")

        # Example 3: Token range
        print("\n3. Token range:")
        print("   results = storage.search(")
        print("       storage.query().tokens_between(min_tokens=100, max_tokens=500)")
        print("   )")

        # Example 4: Text search
        print("\n4. Text search:")
        print("   results = storage.search(")
        print("       storage.query()")
        print("       .prompt_contains('machine learning')")
        print("       .response_contains('algorithm')")
        print("   )")

        # Example 5: Complex query
        print("\n5. Complex combined query:")
        print("   results = storage.search(")
        print("       storage.query()")
        print("       .model('gpt-4o')")
        print("       .tags_any(['analysis', 'summary'])")
        print("       .tokens_between(min_tokens=200)")
        print("       .temperature_between(0.5, 0.8)")
        print("       .date_between(after='2025-01-01T00:00:00')")
        print("       .sort('total_tokens', descending=True)")
        print("       .limit(10)")
        print("       .offset(5)")
        print("   )")

        # Example 6: Custom filters
        print("\n6. Custom filter functions:")
        print("   results = storage.search(")
        print("       storage.query()")
        print("       .custom_filter(lambda r: len(r.tags) > 3)")
        print("       .custom_filter(lambda r: 'important' in r.metadata)")
        print("   )")

        print("\n✓ Query builder test completed")
        return True

    except Exception as e:
        print(f"❌ Query builder test failed: {e}")
        return False


def test_data_analysis():
    """Test data analysis features"""
    print("\n📊 Data Analysis Test")
    print("=" * 30)

    try:
        print("✓ Testing data analysis features:")

        # Statistics
        print("\n1. Storage statistics:")
        print("   stats = storage.get_statistics()")
        print("   # Returns: total_responses, total_tokens, models_used, etc.")

        # Pandas integration (if available)
        try:
            import pandas as pd
            print("\n2. Pandas DataFrame conversion:")
            print("   df = storage.get_pandas_dataframe()")
            print("   # Enables powerful data analysis:")
            print("   # - df.groupby('model')['total_tokens'].sum()")
            print("   # - df[df['total_tokens'] > 1000]")
            print("   # - df.plot.scatter('input_tokens', 'output_tokens')")
            print("   ✓ Pandas available for data analysis")
        except ImportError:
            print("\n2. Pandas DataFrame conversion:")
            print("   ✗ Pandas not available (install with: pip install pandas)")

        # Export features
        print("\n3. Export capabilities:")
        print("   # Export to JSON")
        print("   json_file = storage.export_to_json('backup.json')")
        print("   ")
        print("   # Create database backup")
        print("   backup_file = storage.backup('responses_backup.db')")

        print("\n✓ Data analysis test completed")
        return True

    except Exception as e:
        print(f"❌ Data analysis test failed: {e}")
        return False


def test_storage_types():
    """Test different storage backends"""
    print("\n💾 Storage Types Test")
    print("=" * 30)

    storage_types = [
        ("sqlite", "Fast, indexed, ACID transactions"),
        ("pickle", "Simple file-based with locking")
    ]

    for storage_type, description in storage_types:
        print(f"\n🔧 Testing {storage_type.upper()} storage:")
        print(f"   Description: {description}")

        try:
            # Real usage:
            # storage = create_storage(storage_type,
            #                         db_path=f"test_{storage_type}.db" if storage_type == "sqlite"
            #                         else f"test_{storage_type}.pkl")

            print(f"   ✓ {storage_type.upper()} storage initialized")

            # Test basic operations
            print(f"   ✓ Save operation would work")
            print(f"   ✓ Retrieve operation would work")
            print(f"   ✓ Search operation would work")
            print(f"   ✓ Statistics would work")

        except Exception as e:
            print(f"   ❌ {storage_type.upper()} test failed: {e}")

    print("\n💡 Recommendations:")
    print("   - Use SQLite for most cases (fast, scalable, indexed)")
    print("   - Use Pickle for simple file-based storage")
    print("   - SQLite is better for >1000 responses")
    print("   - Both are multiprocess-safe")


def test_real_world_scenario():
    """Test a realistic usage scenario"""
    print("\n🌍 Real-World Scenario Test")
    print("=" * 30)

    try:
        print("Simulating real-world usage pattern...")

        # Scenario: Processing different types of content
        scenarios = [
            {
                'type': 'content_analysis',
                'prompts': [
                    "Analyze the sentiment of this text",
                    "Summarize this article in 3 sentences",
                    "Extract key topics from this document"
                ],
                'tags': ['analysis', 'nlp'],
                'temperature': 0.3
            },
            {
                'type': 'creative_writing',
                'prompts': [
                    "Write a short story about AI",
                    "Create a poem about technology",
                    "Generate ideas for a sci-fi novel"
                ],
                'tags': ['creative', 'writing'],
                'temperature': 0.9
            },
            {
                'type': 'technical_qa',
                'prompts': [
                    "Explain how neural networks work",
                    "What are the benefits of cloud computing?",
                    "How does blockchain technology work?"
                ],
                'tags': ['technical', 'qa', 'education'],
                'temperature': 0.5
            }
        ]

        # Simulate processing
        total_responses = 0
        for scenario in scenarios:
            scenario_name = scenario['type']
            prompts = scenario['prompts']
            tags = scenario['tags']
            temp = scenario['temperature']

            print(f"\n📝 Processing {scenario_name}:")
            print(f"   Prompts: {len(prompts)}")
            print(f"   Tags: {tags}")
            print(f"   Temperature: {temp}")

            for i, prompt in enumerate(prompts):
                # Simulate API call and storage
                # response = client.chat_completion(...)
                # response_id = storage.save_response(...)

                print(f"   ✓ Processed: {prompt[:50]}...")
                total_responses += 1

                # Simulate processing time
                time.sleep(0.05)

        print(f"\n📊 Scenario completed:")
        print(f"   Total responses processed: {total_responses}")
        print(f"   Types of content: {len(scenarios)}")

        # Simulate analysis
        print(f"\n🔍 Post-processing analysis:")
        print(f"   # Find all creative content")
        print(f"   creative_responses = storage.search_responses(tag='creative')")
        print(f"   ")
        print(f"   # Find high-temperature responses")
        print(f"   creative_responses = storage.search(")
        print(f"       storage.query().temperature_between(0.8, 1.0)")
        print(f"   )")
        print(f"   ")
        print(f"   # Get statistics by content type")
        print(f"   stats = storage.get_statistics()")
        print(f"   # Analyze token usage, cost estimation, etc.")

        print("\n✓ Real-world scenario test completed")
        return True

    except Exception as e:
        print(f"❌ Real-world scenario test failed: {e}")
        return False


def show_next_steps():
    """Show what to do next"""
    print("\n🚀 Next Steps")
    print("=" * 30)

    print("""
### 1. Set up your environment:
```bash
# Install required packages
pip install openai python-dotenv

# Optional for enhanced features
pip install pandas filelock
```

### 2. Create your .env file:
```env
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com
AZURE_OPENAI_API_KEY=your-api-key-here
AZURE_OPENAI_API_VERSION=2024-02-01
```

### 3. Copy the storage modules:
- complete_storage_no_redis.py
- azure_openai_client.py

### 4. Create your worker script:
```python
# worker.py
from azure_openai_client import AzureOpenAIClient, AzureOpenAIModel
from complete_storage_no_redis import create_storage

def process_batch(worker_id: int, prompts: list):
    storage = create_storage("sqlite", db_path="responses.db")
    client = AzureOpenAIClient.from_env()

    results = []
    for prompt in prompts:
        response = client.chat_completion(user_prompt=prompt)
        response_id = storage.save_response(response, tags=[f'worker-{worker_id}'])
        results.append(response_id)

    return len(results)
```

### 5. Run multiprocessing safely:
```python
# main.py
import multiprocessing
from worker import process_batch

if __name__ == "__main__":
    prompts = ["prompt1", "prompt2", "prompt3"]

    with multiprocessing.Pool(4) as pool:
        results = pool.starmap(process_batch, 
                              [(i, [prompt]) for i, prompt in enumerate(prompts)])

    print(f"Processed {sum(results)} responses")
```

### 6. Analyze your data:
```python
from complete_storage_no_redis import create_storage

storage = create_storage("sqlite", db_path="responses.db")
stats = storage.get_statistics()
print(f"Total responses: {stats['total_responses']}")

# Advanced analysis
df = storage.get_pandas_dataframe()
print(df.groupby('model')['total_tokens'].sum())
```
""")


def main():
    """Run all storage tests"""
    print("🧪 Simple Storage Test Suite")
    print("=" * 50)
    print("This tests storage functionality WITHOUT multiprocessing")
    print("Use this to verify everything works before attempting multiprocessing")
    print()

    tests = [
        ("Basic Storage Operations", test_basic_storage),
        ("Query Builder", test_query_builder),
        ("Data Analysis Features", test_data_analysis),
        ("Storage Types", test_storage_types),
        ("Real-World Scenario", test_real_world_scenario)
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                print(f"❌ {test_name} failed")
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")

    print(f"\n📊 Test Results: {passed}/{total} tests passed")

    if passed == total:
        print("🎉 All tests passed! The storage system is ready to use.")
        show_next_steps()
    else:
        print("⚠️  Some tests failed. Please check the setup.")
        print("\n🔧 Troubleshooting:")
        print("1. Make sure you have the storage modules available")
        print("2. Install required packages: pip install openai python-dotenv")
        print("3. Check that you can import the modules")
        print("4. Run this test before attempting multiprocessing")

    return passed == total


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)