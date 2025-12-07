#!/usr/bin/env python3
"""
User Description Manager

Maintains per-user descriptions that are updated after each session.
Generates embeddings using OpenAI's text-embedding-3-large model.
"""

import os
import json
from typing import Dict, List, Optional, Any
from pathlib import Path
from collections import defaultdict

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
    from openai import OpenAI
except ImportError:
    raise ImportError("Please install openai: pip install openai>=1.0.0")


def load_user_descriptions(file_path: str = "output/user_descriptions.json") -> Dict[str, Any]:
    """
    Load user descriptions from file.
    
    Args:
        file_path: Path to user descriptions JSON file
        
    Returns:
        Dictionary mapping user_id to user data (description, embedding, etc.)
    """
    if not os.path.exists(file_path):
        return {}
    
    with open(file_path, "r") as f:
        return json.load(f)


def save_user_descriptions(
    user_descriptions: Dict[str, Any],
    file_path: str = "output/user_descriptions.json"
):
    """
    Save user descriptions to file.
    
    Args:
        user_descriptions: Dictionary mapping user_id to user data
        file_path: Path to save the JSON file
    """
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    with open(file_path, "w") as f:
        json.dump(user_descriptions, f, indent=2)


def generate_embedding(
    text: str,
    api_key: Optional[str] = None,
    model: str = "text-embedding-3-large"
) -> List[float]:
    """
    Generate embedding for text using OpenAI API.
    
    Args:
        text: Text to embed
        api_key: OpenAI API key (or set OPENAI_API_KEY env var)
        model: Embedding model to use
        
    Returns:
        List of floats representing the embedding vector
    """
    api_key = api_key or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not found. Set environment variable or pass api_key parameter.")
    
    client = OpenAI(api_key=api_key)
    
    response = client.embeddings.create(
        model=model,
        input=text
    )
    
    return response.data[0].embedding


def _extract_key_themes(task_descriptions: List[str]) -> str:
    """
    Extract key themes from task descriptions to create a concise summary.
    
    Args:
        task_descriptions: List of task description strings
        
    Returns:
        A concise one-sentence summary
    """
    if not task_descriptions:
        return ""
    
    # Common keywords that indicate work types
    keywords = {
        "coding": ["code", "programming", "develop", "script", "function", "class", "variable"],
        "web development": ["web", "html", "css", "javascript", "react", "vue", "frontend", "backend"],
        "data analysis": ["data", "analysis", "spreadsheet", "excel", "database", "query", "sql"],
        "documentation": ["document", "write", "edit", "draft", "report", "note"],
        "communication": ["email", "message", "chat", "slack", "meeting", "call"],
        "design": ["design", "ui", "ux", "mockup", "prototype", "figma"],
        "testing": ["test", "debug", "bug", "error", "fix"],
        "research": ["research", "search", "read", "article", "paper"],
        "administration": ["admin", "configure", "setup", "install", "deploy"]
    }
    
    # Count keyword matches
    theme_counts = defaultdict(int)
    for task_desc in task_descriptions:
        task_lower = task_desc.lower()
        for theme, theme_keywords in keywords.items():
            if any(keyword in task_lower for keyword in theme_keywords):
                theme_counts[theme] += 1
    
    # Get top themes
    if theme_counts:
        sorted_themes = sorted(theme_counts.items(), key=lambda x: x[1], reverse=True)
        top_themes = [theme for theme, count in sorted_themes[:2]]
        
        if len(top_themes) == 1:
            return f"Works on {top_themes[0]}."
        else:
            return f"Primarily works on {top_themes[0]} and {top_themes[1]}."
    
    # If no themes match, use first task description
    first_task = task_descriptions[0]
    # Truncate if too long
    if len(first_task) > 100:
        first_task = first_task[:97] + "..."
    return f"Works on {first_task}."


def generate_user_description_from_session(
    session_data: Dict[str, Any],
    user_id: str,
    existing_description: Optional[str] = None
) -> str:
    """
    Generate or update a user description based on session data.
    
    This creates a brief (one sentence) description of the work the user does.
    If an existing description exists, it will be updated to incorporate new information.
    
    Args:
        session_data: Dictionary containing session information (tasks, descriptions, etc.)
        user_id: User identifier
        existing_description: Existing user description (if any)
        
    Returns:
        Updated user description (one sentence)
    """
    # Extract task descriptions or frame descriptions from session
    task_descriptions = []
    
    # Try to get task descriptions from trajectories
    if "tasks" in session_data:
        for task in session_data["tasks"]:
            task_desc = task.get("task_description", "")
            if task_desc and task_desc != "No description":
                task_descriptions.append(task_desc)
    
    # Try to get descriptions from frame descriptions
    if "descriptions" in session_data:
        descriptions = session_data["descriptions"]
        if isinstance(descriptions, list):
            task_descriptions.extend([d.get("description", "") for d in descriptions if isinstance(d, dict)])
        elif isinstance(descriptions, str):
            task_descriptions.append(descriptions)
    
    # If we have task descriptions, create a summary
    if task_descriptions:
        # Extract key themes
        new_description = _extract_key_themes(task_descriptions)
        
        if existing_description:
            # If we have an existing description, try to merge intelligently
            # For simplicity, if themes are similar, keep existing; otherwise update
            # This is a simple heuristic - could be enhanced
            return new_description  # For now, just update with new info
        else:
            return new_description
    
    # Fallback: generic description
    if existing_description:
        return existing_description
    else:
        return f"User {user_id} performs various computer-based tasks."


def update_user_description(
    user_id: str,
    session_data: Dict[str, Any],
    output_dir: str = "output",
    api_key: Optional[str] = None,
    embedding_model: str = "text-embedding-3-large"
) -> Dict[str, Any]:
    """
    Update user description after processing a session.
    
    Args:
        user_id: User identifier
        session_data: Dictionary containing session information
        output_dir: Output directory for storing user descriptions
        api_key: OpenAI API key (or set OPENAI_API_KEY env var)
        embedding_model: Embedding model to use
        
    Returns:
        Updated user data dictionary
    """
    file_path = os.path.join(output_dir, "user_descriptions.json")
    user_descriptions = load_user_descriptions(file_path)
    
    # Get existing description if available
    existing_data = user_descriptions.get(user_id, {})
    existing_description = existing_data.get("description")
    
    # Generate or update description
    new_description = generate_user_description_from_session(
        session_data,
        user_id,
        existing_description
    )
    
    # Generate embedding
    try:
        embedding = generate_embedding(new_description, api_key, embedding_model)
    except Exception as e:
        print(f"Warning: Failed to generate embedding for user {user_id}: {e}")
        embedding = existing_data.get("embedding")  # Keep existing embedding if generation fails
    
    # Update user data
    user_data = {
        "user_id": user_id,
        "description": new_description,
        "embedding": embedding,
        "num_sessions": existing_data.get("num_sessions", 0) + 1,
        "last_updated": session_data.get("session_name", "unknown")
    }
    
    user_descriptions[user_id] = user_data
    save_user_descriptions(user_descriptions, file_path)
    
    return user_data


def update_user_descriptions_from_trajectories(
    trajectories_file: str,
    output_dir: str = "output",
    api_key: Optional[str] = None,
    embedding_model: str = "text-embedding-3-large"
):
    """
    Update user descriptions based on trajectories with task descriptions.
    
    This function processes trajectories and updates user descriptions
    after analyzing their work patterns.
    
    Args:
        trajectories_file: Path to JSONL file with trajectories and task descriptions
        output_dir: Output directory
        api_key: OpenAI API key
        embedding_model: Embedding model to use
    """
    import json
    from collections import defaultdict
    
    # Load trajectories
    user_sessions = defaultdict(list)
    
    with open(trajectories_file, "r") as f:
        for line in f:
            if line.strip():
                traj = json.loads(line)
                
                # Extract user ID from trajectory
                user_id = "unknown_user"
                frame_path = traj.get("frames", [""])[0] if traj.get("frames") else ""
                
                if frame_path:
                    parts = Path(frame_path).parts
                    for part in parts:
                        if "_session_" in part:
                            user_id = part.split("_session_")[0]
                            break
                
                session = traj.get("session", "")
                if session and "_session_" in session:
                    user_id = session.split("_session_")[0]
                
                # Collect task description
                task_desc = traj.get("task_description", "")
                if task_desc and task_desc != "No description":
                    user_sessions[user_id].append({
                        "task_description": task_desc,
                        "trajectory_id": traj.get("trajectory_id"),
                        "duration": traj.get("duration", 0)
                    })
    
    # Update descriptions for each user
    print(f"\nUpdating user descriptions for {len(user_sessions)} users...")
    
    for user_id, tasks in user_sessions.items():
        session_data = {
            "tasks": tasks,
            "session_name": f"aggregated_{user_id}"
        }
        
        try:
            user_data = update_user_description(
                user_id,
                session_data,
                output_dir,
                api_key,
                embedding_model
            )
            print(f"  Updated {user_id}: {user_data['description']}")
        except Exception as e:
            print(f"  Error updating {user_id}: {e}")


def get_user_description(user_id: str, output_dir: str = "output") -> Optional[Dict[str, Any]]:
    """
    Get user description and embedding.
    
    Args:
        user_id: User identifier
        output_dir: Output directory
        
    Returns:
        User data dictionary or None if not found
    """
    file_path = os.path.join(output_dir, "user_descriptions.json")
    user_descriptions = load_user_descriptions(file_path)
    return user_descriptions.get(user_id)


def get_all_user_descriptions(output_dir: str = "output") -> Dict[str, Any]:
    """
    Get all user descriptions.
    
    Args:
        output_dir: Output directory
        
    Returns:
        Dictionary mapping user_id to user data
    """
    file_path = os.path.join(output_dir, "user_descriptions.json")
    return load_user_descriptions(file_path)


def main():
    """Main entry point for standalone execution."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Update user descriptions and generate embeddings from trajectories"
    )
    parser.add_argument(
        "--trajectories_file",
        default="output/trajectories_with_tasks.jsonl",
        help="Path to trajectories JSONL file (default: output/trajectories_with_tasks.jsonl)"
    )
    parser.add_argument(
        "--output_dir",
        default="output",
        help="Output directory (default: output)"
    )
    parser.add_argument(
        "--api_key",
        default=None,
        help="OpenAI API key (or set OPENAI_API_KEY env var)"
    )
    parser.add_argument(
        "--embedding_model",
        default="text-embedding-3-large",
        help="Embedding model to use (default: text-embedding-3-large)"
    )
    
    args = parser.parse_args()
    
    try:
        update_user_descriptions_from_trajectories(
            args.trajectories_file,
            args.output_dir,
            args.api_key,
            args.embedding_model
        )
        print("\nUser descriptions updated successfully!")
        return 0
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
