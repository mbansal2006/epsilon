"""
Frame-Action Alignment Script

Aligns screenshots with raw actions by timestamp, grouping related events
(click+release pairs, key_press sequences) into semantic actions.
"""

import os
import json
import glob
from pathlib import Path
from typing import List, Dict, Any
from collections import defaultdict


def load_actions(session_dir: str) -> List[Dict[str, Any]]:
    """Load actions.json from a session directory."""
    actions_path = os.path.join(session_dir, "actions.json")
    if not os.path.exists(actions_path):
        return []
    
    with open(actions_path, "r") as f:
        return json.load(f)


def get_frame_timestamp(frame_path: str, session_start_time: float, fps: float = 4.0) -> float:
    """
    Estimate frame timestamp from frame index.
    Assumes frames are captured at constant FPS starting from session start.
    """
    frame_name = os.path.basename(frame_path)
    frame_idx = int(os.path.splitext(frame_name)[0])
    # Estimate: session_start_time + frame_idx * (1/fps) seconds
    return session_start_time + (frame_idx / fps)


def group_click_release_pairs(actions: List[Dict]) -> List[Dict]:
    """
    Group click and release events into single CLICK actions.
    Returns list of grouped actions.
    """
    grouped = []
    i = 0
    
    while i < len(actions):
        action = actions[i]
        
        if action["type"] == "click" and action.get("pressed", True):
            # Look for corresponding release
            click_time = action["time"]
            click_x = action["x"]
            click_y = action["y"]
            
            # Find matching release (within 0.5 seconds, same coordinates)
            release_found = False
            for j in range(i + 1, min(i + 10, len(actions))):  # Check next 10 actions
                next_action = actions[j]
                if (next_action["type"] == "release" and 
                    next_action.get("pressed", False) and
                    abs(next_action["time"] - click_time) < 0.5 and
                    abs(next_action.get("x", click_x) - click_x) < 10 and
                    abs(next_action.get("y", click_y) - click_y) < 10):
                    
                    # Create grouped CLICK action
                    grouped.append({
                        "type": "CLICK",
                        "x": click_x,
                        "y": click_y,
                        "timestamp": click_time,
                        "duration": next_action["time"] - click_time
                    })
                    release_found = True
                    i = j + 1
                    break
            
            if not release_found:
                # Click without release (might be drag or interrupted)
                grouped.append({
                    "type": "CLICK",
                    "x": click_x,
                    "y": click_y,
                    "timestamp": click_time,
                    "duration": None
                })
                i += 1
        elif action["type"] == "key_press":
            # Group key_press sequences into TYPE action
            typed_keys = []
            press_time = action["time"]
            j = i
            
            while j < len(actions) and actions[j]["type"] in ["key_press", "key_release"]:
                if actions[j]["type"] == "key_press":
                    key = actions[j].get("key", "")
                    # Filter out special keys
                    if len(key) == 1 or key.startswith("'") and key.endswith("'"):
                        typed_keys.append(key.strip("'"))
                j += 1
            
            if typed_keys:
                typed_text = "".join(typed_keys)
                grouped.append({
                    "type": "TYPE",
                    "x": None,  # Will be inferred from context
                    "y": None,
                    "timestamp": press_time,
                    "text": typed_text,
                    "keys": typed_keys
                })
            i = j
        else:
            # Skip release events (already handled) and other types
            i += 1
    
    return grouped


def align_frames_with_actions(session_dir: str, fps: float = 4.0) -> List[Dict]:
    """
    Align frames with actions by timestamp.
    Returns list of (frame_path, raw_action) pairs.
    """
    frames_dir = os.path.join(session_dir, "frames")
    if not os.path.exists(frames_dir):
        return []
    
    # Get all frame files
    frame_files = sorted(glob.glob(os.path.join(frames_dir, "*.png")))
    if not frame_files:
        return []
    
    # Load and group actions
    actions = load_actions(session_dir)
    if not actions:
        return []
    
    # Get session start time (first action timestamp)
    session_start_time = min(action["time"] for action in actions)
    
    grouped_actions = group_click_release_pairs(actions)
    if not grouped_actions:
        return []
    
    # Align frames with actions
    aligned_pairs = []
    action_idx = 0
    
    for frame_idx, frame_path in enumerate(frame_files):
        frame_time = get_frame_timestamp(frame_path, session_start_time, fps)
        
        # Find the most recent action before this frame
        # (action that occurred before or at frame time)
        best_action = None
        best_action_idx = None
        
        # Look backwards from current action_idx
        for i in range(action_idx, len(grouped_actions)):
            action = grouped_actions[i]
            if action["timestamp"] <= frame_time:
                best_action = action
                best_action_idx = i
            else:
                break
        
        # If no action found, look backwards from current position
        if best_action is None:
            for i in range(action_idx - 1, -1, -1):
                action = grouped_actions[i]
                if action["timestamp"] <= frame_time:
                    best_action = action
                    best_action_idx = i
                    break
        
        if best_action:
            # Get next frame for temporal context
            next_frame_path = frame_files[frame_idx + 1] if frame_idx + 1 < len(frame_files) else None
            
            aligned_pairs.append({
                "frame_path": frame_path,
                "frame_idx": frame_idx,
                "raw_action": best_action,
                "next_frame_path": next_frame_path,
                "session": os.path.basename(session_dir)
            })
            
            action_idx = best_action_idx + 1
    
    return aligned_pairs


def process_all_sessions(data_dir: str = "data", output_dir: str = "datasets/aligned", fps: float = 4.0, skip_existing: bool = False):
    """Process all sessions and save aligned pairs."""
    os.makedirs(output_dir, exist_ok=True)
    
    # Find all session directories (match pattern: *_session_*)
    session_dirs = sorted(glob.glob(os.path.join(data_dir, "*_session_*")))
    
    print(f"Found {len(session_dirs)} sessions")
    
    all_aligned = []
    skipped = 0
    
    for session_dir in session_dirs:
        session_name = os.path.basename(session_dir)
        output_path = os.path.join(output_dir, f"{session_name}.jsonl")
        
        # Skip if already exists and skip_existing is True
        if skip_existing and os.path.exists(output_path):
            print(f"Skipping {session_name} (already aligned)")
            skipped += 1
            # Load existing aligned pairs to include in combined file
            with open(output_path, "r") as f:
                existing_aligned = [json.loads(line) for line in f if line.strip()]
            all_aligned.extend(existing_aligned)
            continue
        
        print(f"Processing {session_name}...")
        
        aligned = align_frames_with_actions(session_dir, fps=fps)
        print(f"  Aligned {len(aligned)} frame-action pairs")
        
        # Save per-session
        with open(output_path, "w") as f:
            for pair in aligned:
                f.write(json.dumps(pair) + "\n")
        
        all_aligned.extend(aligned)
    
    # Save combined
    combined_path = os.path.join(output_dir, "all_sessions.jsonl")
    with open(combined_path, "w") as f:
        for pair in all_aligned:
            f.write(json.dumps(pair) + "\n")
    
    print(f"\nTotal aligned pairs: {len(all_aligned)}")
    if skipped > 0:
        print(f"Skipped {skipped} already-processed sessions")
    print(f"Saved to {output_dir}/")
    
    return all_aligned


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Align frames with actions")
    parser.add_argument("--data_dir", default="data", help="Directory containing session data")
    parser.add_argument("--output_dir", default="datasets/aligned", help="Output directory")
    parser.add_argument("--fps", type=float, default=4.0, help="Frames per second")
    parser.add_argument("--skip_existing", action="store_true", help="Skip sessions that are already aligned")
    
    args = parser.parse_args()
    
    process_all_sessions(args.data_dir, args.output_dir, args.fps, skip_existing=args.skip_existing)
