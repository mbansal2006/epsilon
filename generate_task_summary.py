#!/usr/bin/env python3
"""
Generate a high-level task summary from descriptions.json.

This script reads descriptions.json and extracts a concise list of actual tasks completed,
answering "what did they do?" in very short, one-sentence format.
"""

import os
import json
import time
from typing import List, Dict, Any, Optional
from tqdm import tqdm

# Load .env file if it exists
env_file = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_file):
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ[key.strip()] = value.strip()

try:
    from xai_sdk import Client
    from xai_sdk.chat import user
except ImportError:
    raise ImportError("Please install xai_sdk: pip install xai-sdk")


def generate_task_summary(
    descriptions: List[Dict[str, Any]],
    client: Client,
    model: str = "grok-4-1-fast-reasoning",
    max_retries: int = 3
) -> List[str]:
    """
    Generate a concise list of completed tasks from descriptions.
    
    Args:
        descriptions: List of description dictionaries from descriptions.json
        client: xAI SDK client
        model: Grok model to use
        max_retries: Maximum number of retries on failure
        
    Returns:
        List of task summary strings (one sentence each)
    """
    # Extract all descriptions
    description_texts = []
    for desc in descriptions:
        desc_text = desc.get("description", "")
        if desc_text and not desc_text.startswith("Error"):
            description_texts.append(desc_text)
    
    if not description_texts:
        return ["No valid descriptions found"]
    
    # Combine all descriptions
    all_descriptions = "\n\n".join([
        f"Description {i+1}:\n{desc}" 
        for i, desc in enumerate(description_texts)
    ])
    
    # Create prompt to extract tasks
    prompt = (
        "You are analyzing a detailed log of user actions and screen changes.\n"
        "Below are multiple descriptions of what happened during different parts of a session.\n\n"
        f"{all_descriptions}\n\n"
        "Your task: Extract the ACTUAL TASKS COMPLETED from these descriptions.\n"
        "Focus on what the user accomplished, not every small action.\n\n"
        "Requirements:\n"
        "- Each task should be ONE sentence maximum\n"
        "- Be very concise and specific\n"
        "- Focus on completed accomplishments, not partial attempts\n"
        "- Remove duplicates and merge similar tasks\n"
        "- Ignore errors, typos, and failed attempts unless they led to something\n"
        "- Format as a simple bulleted list\n\n"
        "Example format:\n"
        "- User launched Python interpreter\n"
        "- User executed a print statement\n"
        "- User created a for loop\n\n"
        "Provide ONLY the list of completed tasks, one per line, starting with '- '"
    )
    
    # Call API with retries
    for attempt in range(max_retries):
        try:
            chat = client.chat.create(model=model)
            chat.append(user(prompt))
            response = chat.sample()
            
            # Parse response into list
            tasks = []
            for line in response.content.strip().split('\n'):
                line = line.strip()
                if line.startswith('-') or line.startswith('•'):
                    # Remove bullet and clean up
                    task = line.lstrip('- •').strip()
                    if task:
                        tasks.append(task)
                elif line and not line.startswith('#') and len(line) > 10:
                    # Also capture lines that look like tasks even without bullets
                    tasks.append(line.strip())
            
            return tasks if tasks else [response.content.strip()]
            
        except Exception as e:
            if attempt == max_retries - 1:
                raise RuntimeError(f"Failed to generate summary after {max_retries} attempts: {e}")
            print(f"  Retry {attempt + 1}/{max_retries}: {e}")
            time.sleep(2 ** attempt)  # Exponential backoff
    
    raise RuntimeError("Failed after all retries")


def process_session(
    session_dir: str,
    api_key: Optional[str] = None,
    model: str = "grok-4-1-fast-reasoning",
    output_file: Optional[str] = None
) -> Dict[str, Any]:
    """
    Process a session directory and generate task summary from descriptions.json.
    
    Args:
        session_dir: Path to session directory (e.g., "data/mahirbansal_session_001")
        api_key: xAI API key (or set XAI_API_KEY or GROK_API_KEY env var)
        model: Grok model to use
        output_file: Optional path to save results (default: session_dir/task_summary.json)
        
    Returns:
        Dictionary with task summary
    """
    session_dir = os.path.abspath(session_dir)
    
    # Load descriptions
    descriptions_file = os.path.join(session_dir, "descriptions.json")
    if not os.path.exists(descriptions_file):
        raise FileNotFoundError(f"Descriptions file not found: {descriptions_file}")
    
    with open(descriptions_file, "r") as f:
        descriptions = json.load(f)
    
    if not descriptions:
        print(f"No descriptions found in {descriptions_file}")
        return {"tasks": [], "output_file": None}
    
    # Initialize client
    api_key = api_key or os.getenv("XAI_API_KEY") or os.getenv("GROK_API_KEY")
    if not api_key:
        raise ValueError("XAI_API_KEY or GROK_API_KEY not found. Set environment variable or pass api_key parameter.")
    
    client = Client(api_key=api_key)
    
    # Generate summary
    print(f"Generating task summary from {len(descriptions)} descriptions...")
    tasks = generate_task_summary(descriptions, client, model)
    
    # Create result
    result = {
        "session_dir": session_dir,
        "num_descriptions": len(descriptions),
        "tasks": tasks,
        "num_tasks": len(tasks)
    }
    
    # Save results
    output_file = output_file or os.path.join(session_dir, "task_summary.json")
    with open(output_file, "w") as f:
        json.dump(result, f, indent=2)
    
    # Also save as simple text file for easy reading
    text_output_file = os.path.join(session_dir, "task_summary.txt")
    with open(text_output_file, "w") as f:
        f.write("Tasks Completed:\n")
        f.write("=" * 50 + "\n\n")
        for i, task in enumerate(tasks, 1):
            f.write(f"{i}. {task}\n")
    
    print(f"\nSaved task summary to:")
    print(f"  JSON: {output_file}")
    print(f"  Text: {text_output_file}")
    print(f"\nFound {len(tasks)} completed tasks:")
    for i, task in enumerate(tasks[:10], 1):  # Show first 10
        print(f"  {i}. {task}")
    if len(tasks) > 10:
        print(f"  ... and {len(tasks) - 10} more")
    
    return result


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Generate task summary from descriptions.json"
    )
    parser.add_argument(
        "session_dir",
        help="Path to session directory (e.g., data/mahirbansal_session_001)"
    )
    parser.add_argument(
        "--api_key",
        default=None,
        help="xAI API key (or set XAI_API_KEY or GROK_API_KEY env var)"
    )
    parser.add_argument(
        "--model",
        default="grok-4-1-fast-reasoning",
        choices=["grok-4-1-fast-reasoning"],
        help="Grok model to use"
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output JSON file path (default: session_dir/task_summary.json)"
    )
    
    args = parser.parse_args()
    
    try:
        process_session(
            session_dir=args.session_dir,
            api_key=args.api_key,
            model=args.model,
            output_file=args.output
        )
    except Exception as e:
        print(f"Error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
