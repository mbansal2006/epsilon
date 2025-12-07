#!/usr/bin/env python3
"""
Group actions that have the same before_image and after_image into arrays.
Creates actions_with_images_grouped.json from actions_with_images.json
"""

import json
import os
from collections import defaultdict
from typing import List, Dict, Any


def group_actions_by_frames(actions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Group actions that share the same before_image and after_image.
    
    Args:
        actions: List of action dictionaries with before_image and after_image fields
    
    Returns:
        List of grouped action dictionaries, each containing:
        - before_image: The before frame path
        - after_image: The after frame path
        - actions: Array of actions that occurred between these frames
    """
    # Group actions by (before_image, after_image) tuple
    grouped = defaultdict(list)
    
    for action in actions:
        before = action.get("before_image")
        after = action.get("after_image")
        key = (before, after)
        grouped[key].append(action)
    
    # Convert to list of dictionaries
    result = []
    for (before_image, after_image), action_list in sorted(grouped.items()):
        result.append({
            "before_image": before_image,
            "after_image": after_image,
            "actions": action_list
        })
    
    return result


def process_session(session_dir: str):
    """
    Process a session directory to create grouped actions file.
    
    Args:
        session_dir: Path to the session directory (e.g., "data/mahirbansal_session_002")
    """
    input_path = os.path.join(session_dir, "actions_with_images.json")
    output_path = os.path.join(session_dir, "actions_with_images_grouped.json")
    
    # Load actions_with_images.json
    if not os.path.exists(input_path):
        print(f"Error: {input_path} not found")
        return
    
    with open(input_path, "r") as f:
        actions = json.load(f)
    
    if not actions:
        print(f"Warning: No actions found in {input_path}")
        return
    
    # Group actions
    grouped_actions = group_actions_by_frames(actions)
    
    # Save grouped actions
    with open(output_path, "w") as f:
        json.dump(grouped_actions, f, indent=2)
    
    print(f"Grouped {len(actions)} actions into {len(grouped_actions)} frame transitions")
    print(f"Saved grouped actions → {output_path}")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        session_dir = sys.argv[1]
    else:
        # Default to the session that has actions_with_images.json
        session_dir = "data/mahirbansal_session_002"
    
    process_session(session_dir)
