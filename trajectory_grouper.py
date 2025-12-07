"""
Trajectory Grouper

Groups semanticized actions into logical trajectories based on temporal and semantic similarity.
"""

import os
import json
from typing import List, Dict, Any
from collections import defaultdict


def group_into_trajectories(
    aligned_pairs: List[Dict[str, Any]],
    max_gap_seconds: float = 30.0,
    min_trajectory_length: int = 2
) -> List[Dict[str, Any]]:
    """
    Group aligned frame-action pairs into trajectories.
    
    A trajectory is a sequence of related actions. Trajectories are split when:
    - There's a gap > max_gap_seconds between actions
    - The semantic intent changes significantly (e.g., from "filling_form" to "browsing")
    
    Args:
        aligned_pairs: List of aligned (frame, action) pairs with semantic_actions
        max_gap_seconds: Maximum gap between actions before splitting trajectory
        min_trajectory_length: Minimum number of actions for a valid trajectory
    
    Returns:
        List of trajectory dicts, each containing:
        - frames: List of frame paths
        - raw_actions: List of raw actions
        - semantic_actions: List of semantic actions
        - timestamps: List of timestamps
        - start_time: First action timestamp
        - end_time: Last action timestamp
        - duration: Duration in seconds
    """
    if not aligned_pairs:
        return []
    
    trajectories = []
    current_trajectory = {
        "frames": [],
        "frame_descriptions": [],
        "raw_actions": [],
        "semantic_actions": [],
        "timestamps": [],
        "frame_indices": []
    }
    
    for i, pair in enumerate(aligned_pairs):
        raw_action = pair.get("raw_action", {})
        semantic_action = pair.get("semantic_action", {})
        frame_description = pair.get("frame_description", "")
        frame_path = pair.get("frame_path")
        frame_idx = pair.get("frame_idx", i)
        
        timestamp = raw_action.get("timestamp", 0)
        
        # Check if we should start a new trajectory
        if current_trajectory["timestamps"]:
            last_timestamp = current_trajectory["timestamps"][-1]
            gap = timestamp - last_timestamp
            
            # Split if gap is too large
            if gap > max_gap_seconds:
                # Save current trajectory if it's long enough
                if len(current_trajectory["frames"]) >= min_trajectory_length:
                    trajectories.append(_finalize_trajectory(current_trajectory))
                
                # Start new trajectory
                current_trajectory = {
                    "frames": [],
                    "frame_descriptions": [],
                    "raw_actions": [],
                    "semantic_actions": [],
                    "timestamps": [],
                    "frame_indices": []
                }
            
            # Also split if semantic intent changes dramatically (if available)
            elif len(current_trajectory["semantic_actions"]) > 0 and semantic_action:
                last_intent = current_trajectory["semantic_actions"][-1].get("intent", "")
                current_intent = semantic_action.get("intent", "")
                
                # Split if moving from one major task type to another
                if _should_split_intent(last_intent, current_intent):
                    if len(current_trajectory["frames"]) >= min_trajectory_length:
                        trajectories.append(_finalize_trajectory(current_trajectory))
                    
                    current_trajectory = {
                        "frames": [],
                        "frame_descriptions": [],
                        "raw_actions": [],
                        "semantic_actions": [],
                        "timestamps": [],
                        "frame_indices": []
                    }
        
        # Add to current trajectory
        current_trajectory["frames"].append(frame_path)
        if frame_description:
            current_trajectory["frame_descriptions"].append(frame_description)
        current_trajectory["raw_actions"].append(raw_action)
        if semantic_action:
            current_trajectory["semantic_actions"].append(semantic_action)
        current_trajectory["timestamps"].append(timestamp)
        current_trajectory["frame_indices"].append(frame_idx)
    
    # Add final trajectory
    if len(current_trajectory["frames"]) >= min_trajectory_length:
        trajectories.append(_finalize_trajectory(current_trajectory))
    
    return trajectories


def _should_split_intent(last_intent: str, current_intent: str) -> bool:
    """
    Determine if trajectory should split based on intent change.
    
    Returns True if intents represent different major task categories.
    """
    # Group intents into categories
    form_intents = {"submit_form", "enter_email", "enter_password", "fill_form", "enter_text"}
    browse_intents = {"browse", "navigate", "scroll", "view", "read", "search"}
    communication_intents = {"send_email", "compose", "reply", "message"}
    settings_intents = {"update_settings", "change_preferences", "configure"}
    
    def get_category(intent: str) -> str:
        intent_lower = intent.lower()
        if any(kw in intent_lower for kw in form_intents):
            return "form"
        elif any(kw in intent_lower for kw in browse_intents):
            return "browse"
        elif any(kw in intent_lower for kw in communication_intents):
            return "communication"
        elif any(kw in intent_lower for kw in settings_intents):
            return "settings"
        return "other"
    
    last_cat = get_category(last_intent)
    current_cat = get_category(current_intent)
    
    # Split if moving between major categories
    return last_cat != current_cat and last_cat != "other" and current_cat != "other"


def _finalize_trajectory(trajectory: Dict[str, Any]) -> Dict[str, Any]:
    """Finalize trajectory by adding metadata."""
    timestamps = trajectory["timestamps"]
    
    finalized = {
        **trajectory,
        "start_time": min(timestamps) if timestamps else 0,
        "end_time": max(timestamps) if timestamps else 0,
        "duration": max(timestamps) - min(timestamps) if len(timestamps) > 1 else 0,
        "num_actions": len(trajectory["raw_actions"]),
        "num_frames": len(trajectory["frames"]),
        "num_descriptions": len(trajectory.get("frame_descriptions", []))
    }
    
    return finalized


def load_aligned_pairs(input_file: str) -> List[Dict[str, Any]]:
    """Load aligned pairs from JSONL file."""
    pairs = []
    if not os.path.exists(input_file):
        return pairs
    with open(input_file, "r") as f:
        for line in f:
            if line.strip():
                pairs.append(json.loads(line))
    return pairs


def save_trajectories(trajectories: List[Dict[str, Any]], output_file: str):
    """Save trajectories to JSONL file."""
    with open(output_file, "w") as f:
        for traj in trajectories:
            f.write(json.dumps(traj) + "\n")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Group actions into trajectories")
    parser.add_argument("--input_file", required=True, help="Input JSONL file with aligned pairs")
    parser.add_argument("--output_file", required=True, help="Output JSONL file for trajectories")
    parser.add_argument("--max_gap_seconds", type=float, default=30.0, help="Max gap before splitting trajectory")
    parser.add_argument("--min_trajectory_length", type=int, default=2, help="Min actions per trajectory")
    
    args = parser.parse_args()
    
    print(f"Loading aligned pairs from {args.input_file}...")
    pairs = load_aligned_pairs(args.input_file)
    print(f"Loaded {len(pairs)} pairs")
    
    print("Grouping into trajectories...")
    trajectories = group_into_trajectories(
        pairs,
        max_gap_seconds=args.max_gap_seconds,
        min_trajectory_length=args.min_trajectory_length
    )
    print(f"Created {len(trajectories)} trajectories")
    
    # Print stats
    if trajectories:
        avg_length = sum(t["num_actions"] for t in trajectories) / len(trajectories)
        avg_duration = sum(t["duration"] for t in trajectories) / len(trajectories)
        print(f"Average trajectory length: {avg_length:.1f} actions")
        print(f"Average trajectory duration: {avg_duration:.1f} seconds")
    
    save_trajectories(trajectories, args.output_file)
    print(f"Saved to {args.output_file}")
