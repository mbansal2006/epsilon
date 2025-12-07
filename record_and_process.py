#!/usr/bin/env python3
"""
Complete Recording and Processing Pipeline

This script combines:
1. Recording user actions and screenshots (record.py)
2. Detecting motion checkpoints (detect_motion_checkpoints.py)
3. Generating semantic descriptions for flagged intervals (generate_semantic_descriptions.py)

Usage:
    python record_and_process.py [options]
"""

import os
import sys
import json
import time
import subprocess
import argparse
from pathlib import Path
from typing import Optional, Dict, Any, Set

# Note: We'll run record.py as a subprocess rather than importing it
# This ensures proper signal handling for keyboard/mouse listeners

# Import motion detection
from motion_velocity_detector import MotionVelocityDetector

# Import semantic description generation
from generate_semantic_descriptions import describe_action_group

try:
    from xai_sdk import Client
    from xai_sdk.chat import user, image
except ImportError:
    raise ImportError("Please install xai_sdk: pip install xai-sdk")


def load_checkpoint_flags(session_dir: str) -> Optional[Set[int]]:
    """
    Load checkpoint frame IDs from motion_checkpoint_flags.json.
    
    Args:
        session_dir: Path to session directory
    
    Returns:
        Set of flagged frame IDs, or None if file doesn't exist
    """
    flags_path = os.path.join(session_dir, "motion_checkpoint_flags.json")
    
    if not os.path.exists(flags_path):
        return None
    
    with open(flags_path, "r") as f:
        flags_data = json.load(f)
    
    checkpoint_ids = flags_data.get("checkpoint_frame_ids", [])
    return set(checkpoint_ids)


def extract_frame_id_from_path(image_path: str) -> Optional[int]:
    """
    Extract frame ID from image path.
    
    Args:
        image_path: Path like "frames/0010.png" or "data/session/frames/0010.png"
    
    Returns:
        Frame ID as integer, or None if parsing fails
    """
    filename = os.path.basename(image_path)
    try:
        frame_id = int(filename.replace(".png", ""))
        return frame_id
    except (ValueError, AttributeError):
        return None


def filter_action_groups_by_checkpoints(
    action_groups: list,
    checkpoint_frame_ids: Set[int]
) -> list:
    """
    Filter action groups to only include those with flagged frames.
    
    An action group is included if its after_image frame ID is in the checkpoint set.
    
    Args:
        action_groups: List of action group dictionaries
        checkpoint_frame_ids: Set of flagged frame IDs
    
    Returns:
        Filtered list of action groups
    """
    filtered = []
    for group in action_groups:
        after_image = group.get("after_image", "")
        frame_id = extract_frame_id_from_path(after_image)
        
        if frame_id is not None and frame_id in checkpoint_frame_ids:
            filtered.append(group)
    
    return filtered


def process_session_with_checkpoints(
    session_dir: str,
    api_key: Optional[str] = None,
    model: str = "grok-2-vision-1212",
    detail: str = "high",
    output_file: Optional[str] = None,
    only_flagged: bool = True
) -> Dict[str, Any]:
    """
    Process a session and generate semantic descriptions for checkpoint-flagged intervals.
    
    Args:
        session_dir: Path to session directory
        api_key: xAI API key (or set XAI_API_KEY or GROK_API_KEY env var)
        model: Grok model to use
        detail: Image detail level
        output_file: Optional path to save results
        only_flagged: If True, only process flagged action groups
    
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
    
    # Filter by checkpoints if requested
    if only_flagged:
        checkpoint_frame_ids = load_checkpoint_flags(session_dir)
        if checkpoint_frame_ids is None:
            print(f"Warning: motion_checkpoint_flags.json not found in {session_dir}")
            print(f"Processing all {len(action_groups)} action groups (no filtering)")
        else:
            original_count = len(action_groups)
            action_groups = filter_action_groups_by_checkpoints(action_groups, checkpoint_frame_ids)
            filtered_count = len(action_groups)
            print(f"Filtered action groups: {original_count} → {filtered_count} ({filtered_count/original_count*100:.1f}%)")
            print(f"Only processing groups with checkpoint-flagged frames")
    
    # Initialize client
    api_key = api_key or os.getenv("XAI_API_KEY") or os.getenv("GROK_API_KEY")
    if not api_key:
        raise ValueError("XAI_API_KEY or GROK_API_KEY not found. Set environment variable or pass api_key parameter.")
    
    client = Client(api_key=api_key)
    
    # Process each group
    descriptions = []
    print(f"\nProcessing {len(action_groups)} action groups...")
    
    from tqdm import tqdm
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
    success_count = len([d for d in descriptions if not d['description'].startswith('Error')])
    print(f"Successfully processed {success_count}/{len(descriptions)} groups")
    
    return {"descriptions": descriptions, "output_file": output_file}


def detect_motion_checkpoints(
    session_dir: str,
    compression_width: int = 320,
    dark_threshold: int = 128,
    velocity_method: str = "centroid",
    acceleration_threshold: float = 0.5,
    smoothing_window: int = 3,
    min_velocity: float = 1.0
) -> Dict[str, Any]:
    """
    Detect motion checkpoints for a session.
    
    Args:
        session_dir: Path to session directory
        compression_width: Target width for image compression
        dark_threshold: Grayscale threshold for dark point detection
        velocity_method: Velocity calculation method
        acceleration_threshold: Minimum acceleration change to flag as checkpoint
        smoothing_window: Moving average window size
        min_velocity: Minimum velocity to consider
    
    Returns:
        Dictionary with checkpoint detection results
    """
    print("\n" + "="*60)
    print("STEP 2: Detecting motion checkpoints")
    print("="*60)
    
    detector = MotionVelocityDetector(
        compression_width=compression_width,
        dark_threshold=dark_threshold,
        velocity_method=velocity_method,
        acceleration_threshold=acceleration_threshold,
        smoothing_window=smoothing_window,
        min_velocity=min_velocity
    )
    
    results = detector.process_session(
        session_dir=session_dir,
        grouped_actions_file="actions_with_images_grouped.json"
    )
    
    # Save checkpoint flags
    checkpoint_flags = results["checkpoint_flags"]
    flags_file = os.path.join(session_dir, "motion_checkpoint_flags.json")
    with open(flags_file, 'w') as f:
        json.dump(checkpoint_flags, f, indent=2)
    
    print(f"\n✓ Saved checkpoint flags to: {flags_file}")
    print(f"  Total frames: {checkpoint_flags['total_frames']}")
    print(f"  Checkpoint frames: {checkpoint_flags['checkpoint_count']}")
    print(f"  Checkpoint percentage: {checkpoint_flags['checkpoint_percentage']:.2f}%")
    
    return results


def run_recording() -> str:
    """
    Run the recording script and return the session directory.
    
    Returns:
        Path to the session directory where data was recorded
    """
    print("="*60)
    print("STEP 1: Recording user actions and screenshots")
    print("="*60)
    print("Starting recording...")
    print("Press Ctrl+C to stop recording.")
    print()
    
    # Get the session directory that will be created
    # We need to determine it before recording starts
    user_id = os.getenv("USER_ID") or os.getenv("USER") or "unknown_user"
    base_dir = "data"
    os.makedirs(base_dir, exist_ok=True)
    
    # Find the next session number
    i = 1
    while True:
        session_name = f"{user_id}_session_{i:03d}"
        session_path = os.path.join(base_dir, session_name)
        if not os.path.exists(session_path):
            break
        i += 1
    
    expected_session_dir = session_path
    
    # Run record.py as a subprocess
    # This allows proper signal handling and clean separation
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        record_script = os.path.join(script_dir, "record.py")
        
        if not os.path.exists(record_script):
            raise FileNotFoundError(f"record.py not found at {record_script}")
        
        # Run record.py - it will block until Ctrl+C
        result = subprocess.run(
            [sys.executable, record_script],
            cwd=script_dir
        )
        
        # Check if recording completed successfully
        if result.returncode != 0 and result.returncode != -2:  # -2 is SIGINT (Ctrl+C)
            raise RuntimeError(f"Recording failed with return code {result.returncode}")
            
    except KeyboardInterrupt:
        print("\nRecording interrupted by user")
        raise
    except FileNotFoundError as e:
        raise RuntimeError(f"Could not find record.py: {e}")
    except Exception as e:
        raise RuntimeError(f"Recording failed: {e}")
    
    # Verify session directory was created
    if not os.path.exists(expected_session_dir):
        # Fallback: find the most recently created session directory
        session_dirs = []
        if os.path.exists(base_dir):
            for item in os.listdir(base_dir):
                item_path = os.path.join(base_dir, item)
                if os.path.isdir(item_path) and "_session_" in item:
                    session_dirs.append((item_path, os.path.getctime(item_path)))
        
        if not session_dirs:
            raise RuntimeError("No session directory found after recording")
        
        session_dirs.sort(key=lambda x: x[1], reverse=True)
        expected_session_dir = session_dirs[0][0]
    
    # Verify required files exist
    required_files = [
        "actions.json",
        "actions_with_images_grouped.json",
        "frames"
    ]
    for req_file in required_files:
        req_path = os.path.join(expected_session_dir, req_file)
        if not os.path.exists(req_path):
            raise RuntimeError(f"Required file/directory not found: {req_path}")
    
    print(f"\n✓ Recording complete!")
    print(f"  Session directory: {expected_session_dir}")
    
    return expected_session_dir


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Complete recording and processing pipeline",
        epilog="""
Examples:
  # Full pipeline: record, detect checkpoints, generate descriptions
  python record_and_process.py

  # Process existing session (skip recording)
  python record_and_process.py --session_dir data/mbansal_session_001

  # Skip checkpoint detection (process all frames)
  python record_and_process.py --session_dir data/mbansal_session_001 --skip_checkpoints --process_all

  # Only detect checkpoints (skip descriptions)
  python record_and_process.py --session_dir data/mbansal_session_001 --skip_descriptions
        """,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--session_dir",
        default=None,
        help="Path to existing session directory (skip recording if provided)"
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
        "--skip_recording",
        action="store_true",
        help="Skip recording step (requires --session_dir)"
    )
    parser.add_argument(
        "--skip_checkpoints",
        action="store_true",
        help="Skip checkpoint detection step"
    )
    parser.add_argument(
        "--skip_descriptions",
        action="store_true",
        help="Skip semantic description generation"
    )
    parser.add_argument(
        "--process_all",
        action="store_true",
        help="Process all action groups (ignore checkpoint flags)"
    )
    # Motion detection parameters
    parser.add_argument(
        "--compression_width",
        type=int,
        default=320,
        help="Target width for image compression (default: 320)"
    )
    parser.add_argument(
        "--dark_threshold",
        type=int,
        default=128,
        help="Grayscale threshold for dark point detection (default: 128)"
    )
    parser.add_argument(
        "--velocity_method",
        choices=["centroid", "optical_flow", "feature_matching"],
        default="centroid",
        help="Velocity calculation method (default: centroid)"
    )
    parser.add_argument(
        "--acceleration_threshold",
        type=float,
        default=0.5,
        help="Minimum acceleration change to flag as checkpoint (default: 0.5)"
    )
    parser.add_argument(
        "--smoothing_window",
        type=int,
        default=3,
        help="Moving average window size (default: 3)"
    )
    parser.add_argument(
        "--min_velocity",
        type=float,
        default=1.0,
        help="Minimum velocity to consider (default: 1.0)"
    )
    
    args = parser.parse_args()
    
    # Determine session directory
    if args.session_dir:
        # Use provided session directory (skip recording)
        session_dir = os.path.abspath(args.session_dir)
        if not os.path.isdir(session_dir):
            print(f"Error: Session directory not found: {session_dir}")
            return 1
        print(f"Using existing session directory: {session_dir}")
    elif args.skip_recording:
        print("Error: --skip_recording requires --session_dir")
        return 1
    else:
        # Run recording to create a new session
        try:
            session_dir = run_recording()
        except KeyboardInterrupt:
            print("\nRecording cancelled by user")
            return 1
        except Exception as e:
            print(f"Error during recording: {e}")
            import traceback
            traceback.print_exc()
            return 1
    
    # Step 2: Detect motion checkpoints
    if not args.skip_checkpoints:
        try:
            detect_motion_checkpoints(
                session_dir=session_dir,
                compression_width=args.compression_width,
                dark_threshold=args.dark_threshold,
                velocity_method=args.velocity_method,
                acceleration_threshold=args.acceleration_threshold,
                smoothing_window=args.smoothing_window,
                min_velocity=args.min_velocity
            )
        except Exception as e:
            print(f"Error during checkpoint detection: {e}")
            import traceback
            traceback.print_exc()
            return 1
    else:
        print("\nSkipping checkpoint detection")
    
    # Step 3: Generate semantic descriptions
    if not args.skip_descriptions:
        print("\n" + "="*60)
        print("STEP 3: Generating semantic descriptions")
        print("="*60)
        try:
            process_session_with_checkpoints(
                session_dir=session_dir,
                api_key=args.api_key,
                model=args.model,
                detail=args.detail,
                only_flagged=not args.process_all
            )
        except Exception as e:
            print(f"Error during description generation: {e}")
            import traceback
            traceback.print_exc()
            return 1
    else:
        print("\nSkipping semantic description generation")
    
    print("\n" + "="*60)
    print("PIPELINE COMPLETE!")
    print("="*60)
    print(f"Session directory: {session_dir}")
    print(f"  - Actions: {os.path.join(session_dir, 'actions.json')}")
    print(f"  - Checkpoint flags: {os.path.join(session_dir, 'motion_checkpoint_flags.json')}")
    print(f"  - Descriptions: {os.path.join(session_dir, 'descriptions.json')}")
    
    return 0


if __name__ == "__main__":
    exit(main())
