#!/usr/bin/env python3
"""
Generate semantic descriptions of user actions using Grok's vision model.

This script processes grouped actions with before/after images and uses Grok Vision
to generate natural language descriptions of what the user did during each action sequence.
"""

import os
import base64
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
    from xai_sdk.chat import user, image
except ImportError:
    raise ImportError("Please install xai_sdk: pip install xai-sdk")


def encode_image(file_path: str) -> str:
    """
    Encode local image to base64 data URL.
    
    Args:
        file_path: Path to image file
        
    Returns:
        Base64 data URL string
    """
    with open(file_path, "rb") as f:
        data = base64.b64encode(f.read()).decode('utf-8')
    # Keep extension for better model understanding
    ext = os.path.splitext(file_path)[1].lower()
    mime = "jpeg" if ext in [".jpg", ".jpeg"] else "png" if ext == ".png" else "webp"
    return f"data:image/{mime};base64,{data}"


def format_action_summary(action: Dict[str, Any]) -> str:
    """
    Format a single action into a readable summary string.
    
    Args:
        action: Action dictionary
        
    Returns:
        Formatted action description
    """
    action_type = action.get("type", "unknown")
    x = action.get("x")
    y = action.get("y")
    button = action.get("button")
    key = action.get("key")
    pressed = action.get("pressed")
    timestamp = action.get("time", 0)
    
    parts = []
    if action_type == "click":
        if pressed is True:
            parts.append(f"Pressed {button or 'mouse button'}")
        elif pressed is False:
            parts.append(f"Released {button or 'mouse button'}")
        else:
            parts.append("Click")
        if x is not None and y is not None:
            parts.append(f"at ({int(x)}, {int(y)})")
    elif action_type == "key_press":
        if key:
            # Clean up key names (remove "Key." prefix)
            key_name = key.replace("Key.", "").lower()
            parts.append(f"Pressed key: {key_name}")
    elif action_type == "release":
        parts.append(f"Released {button or 'mouse button'}")
    else:
        parts.append(action_type)
    
    return " ".join(parts)


def describe_action_group(
    client: Client,
    action_group: Dict[str, Any],
    session_dir: str,
    model: str = "grok-2-vision-1212",
    detail: str = "high",
    max_retries: int = 3
) -> str:
    """
    Generate a semantic description for a group of actions using Grok Vision.
    
    Args:
        client: xAI SDK client
        action_group: Dictionary with 'before_image', 'after_image', and 'actions'
        session_dir: Path to session directory (for resolving image paths)
        model: Grok model to use
        detail: Image detail level ("low", "high", "auto")
        max_retries: Maximum number of retries on failure
        
    Returns:
        Natural language description of what happened
    """
    before_image_rel = action_group.get("before_image", "")
    after_image_rel = action_group.get("after_image", "")
    actions = action_group.get("actions", [])
    
    # Resolve absolute paths
    before_image_path = os.path.join(session_dir, before_image_rel)
    after_image_path = os.path.join(session_dir, after_image_rel)
    
    # Verify images exist
    if not os.path.exists(before_image_path):
        return f"Error: Before image not found: {before_image_path}"
    if not os.path.exists(after_image_path):
        return f"Error: After image not found: {after_image_path}"
    
    # Format actions summary
    actions_summary = []
    start_time = min((a.get("time", 0) for a in actions), default=0)
    for i, action in enumerate(actions):
        action_desc = format_action_summary(action)
        action_time = action.get("time", 0)
        relative_time = action_time - start_time
        actions_summary.append(f"  {i+1}. [{relative_time:.2f}s] {action_desc}")
    
    actions_text = "\n".join(actions_summary)
    
    # Build the prompt
    prompt = (
        "You are an expert UI/UX analyst. Below is a sequence of user actions captured during an application session.\n"
        "Each action includes:\n"
        "- Timestamp (relative to sequence start)\n"
        "- Cursor position and mouse/keyboard events\n"
        "- Screenshot taken immediately BEFORE the actions\n"
        "- Screenshot taken immediately AFTER the actions\n\n"
        "Your job: Describe in clear, chronological natural language exactly what the user did, "
        "what changed on screen, and why certain actions were likely taken. "
        "Reference timestamps and highlight important UI interactions.\n\n"
        "Here are the actions that occurred:\n\n"
        f"{actions_text}\n\n"
        "Provide a concise but detailed description (2-4 sentences) of what happened during this action sequence."
    )
    
    # Build content with images and text using xai_sdk helpers
    before_image_url = encode_image(before_image_path)
    after_image_url = encode_image(after_image_path)
    
    # Call API with retries
    for attempt in range(max_retries):
        try:
            chat = client.chat.create(model=model)
            chat.append(user(
                image(before_image_url, detail=detail),
                "← BEFORE: Screenshot taken before these actions",
                image(after_image_url, detail=detail),
                "→ AFTER: Screenshot taken after these actions",
                prompt
            ))
            response = chat.sample()
            return response.content.strip()
        except Exception as e:
            if attempt == max_retries - 1:
                raise RuntimeError(f"Failed to get description after {max_retries} attempts: {e}")
            print(f"  Retry {attempt + 1}/{max_retries}: {e}")
            time.sleep(2 ** attempt)  # Exponential backoff
    
    raise RuntimeError("Failed after all retries")


def process_session(
    session_dir: str,
    api_key: Optional[str] = None,
    model: str = "grok-2-vision-1212",
    detail: str = "high",
    output_file: Optional[str] = None
) -> Dict[str, Any]:
    """
    Process a session directory and generate semantic descriptions for all action groups.
    
    Args:
        session_dir: Path to session directory (e.g., "data/mahirbansal_session_001")
        api_key: xAI API key (or set XAI_API_KEY or GROK_API_KEY env var)
        model: Grok model to use
        detail: Image detail level
        output_file: Optional path to save results (default: session_dir/descriptions.json)
        
    Returns:
        Dictionary with descriptions for each action group
    """
    session_dir = os.path.abspath(session_dir)
    
    # Load grouped actions
    grouped_file = os.path.join(session_dir, "actions_with_images_grouped.json")
    if not os.path.exists(grouped_file):
        raise FileNotFoundError(f"Grouped actions file not found: {grouped_file}")
    
    with open(grouped_file, "r") as f:
        action_groups = json.load(f)
    
    if not action_groups:
        print(f"No action groups found in {grouped_file}")
        return {}
    
    # Initialize client
    api_key = api_key or os.getenv("XAI_API_KEY") or os.getenv("GROK_API_KEY")
    if not api_key:
        raise ValueError("XAI_API_KEY or GROK_API_KEY not found. Set environment variable or pass api_key parameter.")
    
    client = Client(api_key=api_key)
    
    # Process each group
    descriptions = []
    print(f"Processing {len(action_groups)} action groups...")
    
    for i, group in enumerate(tqdm(action_groups, desc="Generating descriptions")):
        try:
            description = describe_action_group(
                client=client,
                action_group=group,
                session_dir=session_dir,
                model=model,
                detail=detail
            )
            
            # Create result entry
            result = {
                "group_index": i,
                "before_image": group.get("before_image"),
                "after_image": group.get("after_image"),
                "num_actions": len(group.get("actions", [])),
                "description": description,
                "actions": group.get("actions", [])
            }
            descriptions.append(result)
            
            # Small delay to avoid rate limiting
            time.sleep(0.5)
            
        except Exception as e:
            print(f"\nError processing group {i}: {e}")
            descriptions.append({
                "group_index": i,
                "before_image": group.get("before_image"),
                "after_image": group.get("after_image"),
                "num_actions": len(group.get("actions", [])),
                "description": f"Error: {str(e)}",
                "actions": group.get("actions", [])
            })
    
    # Save results
    output_file = output_file or os.path.join(session_dir, "descriptions.json")
    with open(output_file, "w") as f:
        json.dump(descriptions, f, indent=2)
    
    print(f"\nSaved descriptions to: {output_file}")
    print(f"Successfully processed {len([d for d in descriptions if not d['description'].startswith('Error')])}/{len(descriptions)} groups")
    
    return {"descriptions": descriptions, "output_file": output_file}


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Generate semantic descriptions of user actions using Grok Vision"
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
        default="grok-2-vision-1212",
        choices=["grok-2-vision-1212"],
        help="Grok model to use"
    )
    parser.add_argument(
        "--detail",
        default="high",
        choices=["low", "high", "auto"],
        help="Image detail level"
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output file path (default: session_dir/descriptions.json)"
    )
    
    args = parser.parse_args()
    
    try:
        process_session(
            session_dir=args.session_dir,
            api_key=args.api_key,
            model=args.model,
            detail=args.detail,
            output_file=args.output
        )
    except Exception as e:
        print(f"Error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
