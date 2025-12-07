#!/usr/bin/env python3
"""
Generate aggregated descriptions list and task type summary for all sessions.

This script:
1. Collects all descriptions from all sessions
2. Generates a list of descriptions for each session
3. Uses Grok 4.1 to generate a high-level summary of the type of tasks
"""

import os
import json
import time
from typing import List, Dict, Any, Optional
from pathlib import Path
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


def find_sessions(data_dir: str = "data") -> List[str]:
    """
    Find all session directories in the data directory.
    
    Args:
        data_dir: Path to data directory
        
    Returns:
        List of session directory paths
    """
    data_path = Path(data_dir)
    if not data_path.exists():
        return []
    
    sessions = []
    for item in data_path.iterdir():
        if item.is_dir() and not item.name.startswith('.'):
            # Check if it has a descriptions.json file
            desc_file = item / "descriptions.json"
            if desc_file.exists():
                sessions.append(str(item))
    
    return sorted(sessions)


def collect_session_descriptions(session_dir: str) -> Dict[str, Any]:
    """
    Collect descriptions from a session directory.
    
    Args:
        session_dir: Path to session directory
        
    Returns:
        Dictionary with session info and descriptions
    """
    session_path = Path(session_dir)
    descriptions_file = session_path / "descriptions.json"
    
    if not descriptions_file.exists():
        return None
    
    with open(descriptions_file, "r") as f:
        descriptions = json.load(f)
    
    # Extract just the description texts
    description_texts = []
    for desc in descriptions:
        desc_text = desc.get("description", "")
        if desc_text and not desc_text.startswith("Error"):
            description_texts.append(desc_text)
    
    return {
        "session_name": session_path.name,
        "session_dir": str(session_path),
        "num_descriptions": len(descriptions),
        "num_valid_descriptions": len(description_texts),
        "descriptions": description_texts,
        "full_descriptions": descriptions  # Keep full data too
    }


def generate_task_type_summary(
    all_session_data: List[Dict[str, Any]],
    client: Client,
    model: str = "grok-4-1-fast-reasoning",
    max_retries: int = 3
) -> str:
    """
    Generate a high-level summary of the TYPE of tasks from all sessions.
    
    Args:
        all_session_data: List of session data dictionaries
        client: xAI SDK client
        model: Grok model to use
        max_retries: Maximum number of retries on failure
        
    Returns:
        Summary string describing the type of tasks
    """
    # Collect all descriptions from all sessions
    all_descriptions = []
    for session_data in all_session_data:
        session_name = session_data["session_name"]
        descriptions = session_data["descriptions"]
        for i, desc in enumerate(descriptions):
            all_descriptions.append(f"[Session: {session_name}, Description {i+1}]\n{desc}")
    
    if not all_descriptions:
        return "No descriptions found in any session."
    
    # Create a summary of what we have
    total_sessions = len(all_session_data)
    total_descriptions = sum(s["num_valid_descriptions"] for s in all_session_data)
    
    # Sample descriptions (use first few from each session to avoid token limits)
    sample_descriptions = []
    for session_data in all_session_data:
        session_name = session_data["session_name"]
        descriptions = session_data["descriptions"][:5]  # First 5 from each session
        for i, desc in enumerate(descriptions):
            sample_descriptions.append(f"[Session: {session_name}]\n{desc}")
    
    # Combine sample descriptions
    sample_text = "\n\n---\n\n".join(sample_descriptions)
    
    # Create prompt to analyze task types
    prompt = (
        "You are analyzing user interaction logs from multiple sessions.\n"
        f"I have collected {total_descriptions} action descriptions across {total_sessions} sessions.\n\n"
        "Below are sample descriptions from these sessions:\n\n"
        f"{sample_text}\n\n"
        "Your task: Analyze these descriptions and provide a HIGH-LEVEL SUMMARY of the TYPE of tasks "
        "the user is performing.\n\n"
        "Focus on:\n"
        "- What category/domain of work is this? (e.g., web browsing, coding, document editing, data analysis)\n"
        "- What applications or tools are being used?\n"
        "- What is the general nature of the tasks? (e.g., communication, content creation, research, development)\n"
        "- Are there patterns or themes across sessions?\n\n"
        "Provide a concise but comprehensive summary (2-4 paragraphs) that describes:\n"
        "1. The primary domain/category of work\n"
        "2. The types of applications or tools involved\n"
        "3. The general nature and patterns of tasks\n"
        "4. Any notable characteristics or themes\n\n"
        "Be specific and insightful - this summary should help understand what kind of user activity "
        "is being captured overall."
    )
    
    # Call API with retries
    for attempt in range(max_retries):
        try:
            chat = client.chat.create(model=model)
            chat.append(user(prompt))
            response = chat.sample()
            return response.content.strip()
        except Exception as e:
            if attempt == max_retries - 1:
                raise RuntimeError(f"Failed to generate summary after {max_retries} attempts: {e}")
            print(f"  Retry {attempt + 1}/{max_retries}: {e}")
            time.sleep(2 ** attempt)  # Exponential backoff
    
    raise RuntimeError("Failed after all retries")


def process_all_sessions(
    data_dir: str = "data",
    output_dir: str = "output",
    api_key: Optional[str] = None,
    model: str = "grok-4-1-fast-reasoning"
) -> Dict[str, Any]:
    """
    Process all sessions and generate aggregated descriptions list and task type summary.
    
    Args:
        data_dir: Path to data directory
        output_dir: Path to output directory
        api_key: xAI API key (or set XAI_API_KEY or GROK_API_KEY env var)
        model: Grok model to use
        
    Returns:
        Dictionary with results
    """
    # Find all sessions
    print(f"Scanning for sessions in {data_dir}...")
    sessions = find_sessions(data_dir)
    
    if not sessions:
        print(f"No sessions with descriptions.json found in {data_dir}")
        return {"sessions": [], "error": "No sessions found"}
    
    print(f"Found {len(sessions)} sessions:")
    for session in sessions:
        print(f"  - {os.path.basename(session)}")
    
    # Collect descriptions from each session
    print("\nCollecting descriptions from sessions...")
    all_session_data = []
    for session_dir in tqdm(sessions, desc="Loading sessions"):
        session_data = collect_session_descriptions(session_dir)
        if session_data:
            all_session_data.append(session_data)
    
    if not all_session_data:
        print("No valid session data found")
        return {"sessions": [], "error": "No valid session data"}
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Generate list of descriptions for each session
    print("\nGenerating descriptions list...")
    descriptions_by_session = {}
    all_descriptions_list = []
    
    for session_data in all_session_data:
        session_name = session_data["session_name"]
        descriptions_by_session[session_name] = {
            "session_name": session_name,
            "session_dir": session_data["session_dir"],
            "num_descriptions": session_data["num_valid_descriptions"],
            "descriptions": session_data["descriptions"]
        }
        all_descriptions_list.extend(session_data["descriptions"])
    
    # Save descriptions list
    descriptions_output = {
        "total_sessions": len(all_session_data),
        "total_descriptions": len(all_descriptions_list),
        "sessions": descriptions_by_session,
        "all_descriptions": all_descriptions_list
    }
    
    descriptions_file = os.path.join(output_dir, "all_session_descriptions.json")
    with open(descriptions_file, "w") as f:
        json.dump(descriptions_output, f, indent=2)
    
    print(f"Saved descriptions list to: {descriptions_file}")
    
    # Also save a simple text version
    descriptions_text_file = os.path.join(output_dir, "all_session_descriptions.txt")
    with open(descriptions_text_file, "w") as f:
        f.write("=" * 80 + "\n")
        f.write("ALL SESSION DESCRIPTIONS\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Total Sessions: {len(all_session_data)}\n")
        f.write(f"Total Descriptions: {len(all_descriptions_list)}\n\n")
        
        for session_name, session_info in descriptions_by_session.items():
            f.write("\n" + "=" * 80 + "\n")
            f.write(f"SESSION: {session_name}\n")
            f.write("=" * 80 + "\n")
            f.write(f"Number of descriptions: {session_info['num_descriptions']}\n\n")
            for i, desc in enumerate(session_info["descriptions"], 1):
                f.write(f"Description {i}:\n")
                f.write(f"{desc}\n\n")
    
    print(f"Saved descriptions text to: {descriptions_text_file}")
    
    # Generate task type summary using Grok 4.1
    print("\nGenerating task type summary using Grok 4.1...")
    api_key = api_key or os.getenv("XAI_API_KEY") or os.getenv("GROK_API_KEY")
    if not api_key:
        raise ValueError("XAI_API_KEY or GROK_API_KEY not found. Set environment variable or pass api_key parameter.")
    
    client = Client(api_key=api_key)
    
    task_type_summary = generate_task_type_summary(all_session_data, client, model)
    
    # Save task type summary
    summary_output = {
        "total_sessions": len(all_session_data),
        "total_descriptions": len(all_descriptions_list),
        "task_type_summary": task_type_summary,
        "sessions_analyzed": [s["session_name"] for s in all_session_data]
    }
    
    summary_file = os.path.join(output_dir, "task_type_summary.json")
    with open(summary_file, "w") as f:
        json.dump(summary_output, f, indent=2)
    
    # Also save as text file
    summary_text_file = os.path.join(output_dir, "task_type_summary.txt")
    with open(summary_text_file, "w") as f:
        f.write("=" * 80 + "\n")
        f.write("TASK TYPE SUMMARY\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Generated from {len(all_session_data)} sessions\n")
        f.write(f"Total descriptions analyzed: {len(all_descriptions_list)}\n\n")
        f.write("-" * 80 + "\n\n")
        f.write(task_type_summary)
        f.write("\n")
    
    print(f"\nSaved task type summary to:")
    print(f"  JSON: {summary_file}")
    print(f"  Text: {summary_text_file}")
    
    print("\n" + "=" * 80)
    print("TASK TYPE SUMMARY")
    print("=" * 80)
    print(task_type_summary)
    print("=" * 80)
    
    return {
        "sessions": all_session_data,
        "descriptions_file": descriptions_file,
        "descriptions_text_file": descriptions_text_file,
        "summary_file": summary_file,
        "summary_text_file": summary_text_file,
        "task_type_summary": task_type_summary
    }


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Generate aggregated descriptions list and task type summary for all sessions"
    )
    parser.add_argument(
        "--data_dir",
        default="data",
        help="Path to data directory (default: data)"
    )
    parser.add_argument(
        "--output_dir",
        default="output",
        help="Path to output directory (default: output)"
    )
    parser.add_argument(
        "--api_key",
        default=None,
        help="xAI API key (or set XAI_API_KEY or GROK_API_KEY env var)"
    )
    parser.add_argument(
        "--model",
        default="grok-4-1-fast-reasoning",
        choices=["grok-4-1-fast-reasoning", "grok-2-vision-1212"],
        help="Grok model to use (default: grok-4-1-fast-reasoning)"
    )
    
    args = parser.parse_args()
    
    try:
        process_all_sessions(
            data_dir=args.data_dir,
            output_dir=args.output_dir,
            api_key=args.api_key,
            model=args.model
        )
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
