"""Basic chat completion example using Cache AI Python API."""

import argparse
import os
from cacheai import Client, CacheAIError

DEFAULT_PROMPT = "What is LLM?"

def main():
    """Run a basic chat completion example."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "prompt",
        nargs="?",
        default=os.getenv("CACHEAI_EXAMPLE_PROMPT", DEFAULT_PROMPT),
        help=f"Prompt to send to the chat completion API (default: {DEFAULT_PROMPT!r})",
    )
    args = parser.parse_args()
    prompt = args.prompt

    # Initialize client
    # You can set API keys via environment variables:
    # export CACHEAI_API_KEY="your-cacheai-api-key"
    # export CACHEAI_BASELINE_MODEL_PROVIDER="openai"
    # export CACHEAI_BASELINE_MODEL="google/gemma-3-27b-it"
    # export CACHEAI_BASELINE_MODEL_API_KEY="your-baseline-model-api-key"
    # export CACHEAI_BASELINE_MODEL_BASE_URL="http://localhost:8011/v1"
    
    try:
        client = Client(
            api_key=os.getenv("CACHEAI_API_KEY", "your-cacheai-api-key"),
            baseline_model_provider=os.getenv("CACHEAI_BASELINE_MODEL_PROVIDER", "openai"),
            baseline_model=os.getenv("CACHEAI_BASELINE_MODEL"),
            baseline_model_api_key=os.getenv("CACHEAI_BASELINE_MODEL_API_KEY", "your-baseline-model-api-key"),
            baseline_model_base_url=os.getenv("CACHEAI_BASELINE_MODEL_BASE_URL"),
        )
        
        print("=" * 60)
        print("Cache AI Python API - Chat Completion Example")
        print("=" * 60)
        print()
        
        # Example 1: Simple chat
        print("Example 1: Simple Chat")
        print("-" * 60)
        
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        print(f"User: {prompt}")
        print(f"Assistant: {response.choices[0].message.content}")
        print(f"Cache hit: {response.cache_hit}")
        print()
        
        print("=" * 60)
        print("Examples completed successfully!")
        print("=" * 60)
        
    except CacheAIError as e:
        print(f"Error: {e}")
        print("\nPlease set the following environment variables:")
        print("  CACHEAI_API_KEY")
        print("  CACHEAI_BASELINE_MODEL_PROVIDER")
        print("  CACHEAI_BASELINE_MODEL_API_KEY")


if __name__ == "__main__":
    main()
