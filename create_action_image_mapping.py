#!/usr/bin/env python3
"""
Create a JSON file that maps actions to their corresponding image paths.
Each entry contains:
- The action dictionary
- image_before: filepath to the frame before the action
- image_after: filepath to the frame after the action
"""

import os
import json
import glob
from typing import List, Dict, Any


def get_frame_id_from_timestamp(action_time: float, session_start_time: float, fps: float = 4.0) -> int:
    """
    Estimate frame ID from action timestamp.
    Frames are captured at constant FPS starting from session start.
    """
    elapsed_time = action_time - session_start_time
    frame_id = int(elapsed_time * fps)
    return max(0, frame_id)


def create_action_image_mapping(session_dir: str, fps: float = 4.0) -> List[Dict[str, Any]]:
    """
    Create a mapping of actions to their before/after image paths.
    
    Args:
        session_dir: Path to the session directory (e.g., "data/mahirbansal_session_001")
        fps: Frames per second (default 4.0)
    
    Returns:
        List of dictionaries, each containing:
        - action: The original action dictionary
        - image_before: Filepath to the frame before the action
        - image_after: Filepath to the frame after the action (or None if no next frame)
    """
    actions_path = os.path.join(session_dir, "actions.json")
    metadata_path = os.path.join(session_dir, "metadata.json")
    frames_dir = os.path.join(session_dir, "frames")
    
    # Load actions
    if not os.path.exists(actions_path):
        print(f"Warning: {actions_path} not found")
        return []
    
    with open(actions_path, "r") as f:
        actions = json.load(f)
    
    if not actions:
        return []
    
    # Load metadata to get session start time
    session_start_time = None
    if os.path.exists(metadata_path):
        with open(metadata_path, "r") as f:
            metadata = json.load(f)
            session_start_time = metadata.get("start_time")
    
    # If no metadata, use first action's time as session start
    if session_start_time is None:
        session_start_time = min(action["time"] for action in actions)
    
    # Get all frame files
    frame_files = sorted(glob.glob(os.path.join(frames_dir, "*.png")))
    if not frame_files:
        print(f"Warning: No frames found in {frames_dir}")
        return []
    
    num_frames = len(frame_files)
    
    # Create mapping
    mapped_actions = []
    
    for action in actions:
        # Determine frame_id
        if "frame_id" in action:
            frame_id = action["frame_id"]
        else:
            # Estimate from timestamp
            frame_id = get_frame_id_from_timestamp(action["time"], session_start_time, fps)
        
        # Ensure frame_id is within bounds
        frame_id = max(0, min(frame_id, num_frames - 1))
        
        # Get image_before (the frame at or before the action)
        # Using frame_id as "before" since action occurred after this frame was captured
        image_before = None
        if frame_id < num_frames:
            image_before = frame_files[frame_id]
        
        # Get image_after (the next frame after the action)
        image_after = None
        if frame_id + 1 < num_frames:
            image_after = frame_files[frame_id + 1]
        
        # Create entry
        mapped_action = {
            "action": action,
            "image_before": image_before,
            "image_after": image_after
        }
        
        mapped_actions.append(mapped_action)
    
    return mapped_actions


def process_session(session_dir: str, output_path: str = None, fps: float = 4.0):
    """
    Process a single session and save the mapping to a JSON file.
    
    Args:
        session_dir: Path to the session directory
        output_path: Path to save the output JSON (default: session_dir/action_image_mapping.json)
        fps: Frames per second (default 4.0)
    """
    mapped_actions = create_action_image_mapping(session_dir, fps)
    
    if output_path is None:
        output_path = os.path.join(session_dir, "action_image_mapping.json")
    
    with open(output_path, "w") as f:
        json.dump(mapped_actions, f, indent=2)
    
    print(f"Created mapping for {len(mapped_actions)} actions → {output_path}")
    return output_path


def process_all_sessions(data_dir: str = "data", fps: float = 4.0):
    """
    Process all sessions in the data directory.
    """
    if not os.path.exists(data_dir):
        print(f"Error: {data_dir} not found")
        return
    
    # Find all session directories
    session_dirs = [d for d in os.listdir(data_dir) 
                   if os.path.isdir(os.path.join(data_dir, d)) and "session" in d]
    
    if not session_dirs:
        print(f"No session directories found in {data_dir}")
        return
    
    for session_name in sorted(session_dirs):
        session_dir = os.path.join(data_dir, session_name)
        print(f"\nProcessing {session_name}...")
        try:
            process_session(session_dir, fps=fps)
        except Exception as e:
            print(f"Error processing {session_name}: {e}")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        # Process specific session
        session_dir = sys.argv[1]
        output_path = sys.argv[2] if len(sys.argv) > 2 else None
        process_session(session_dir, output_path)
    else:
        # Process all sessions
        process_all_sessions()
