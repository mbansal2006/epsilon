#!/usr/bin/env python3
"""
Simple Interface for Recording and Processing User Sessions

This script provides a simple interface to:
1. Enter user name
2. Start recording
3. Process recordings (analyze images, use vision + LLMs)
4. Update/create embeddings for the expert
"""

import os
import sys
import json
import time
import subprocess
import argparse
from pathlib import Path
from typing import Optional, Dict, Any

# Load .env file if it exists
env_file = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_file):
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ[key.strip()] = value.strip()

# Import processing functions
try:
    from record_and_process import (
        run_recording,
        detect_motion_checkpoints,
        process_session_with_checkpoints
    )
except ImportError as e:
    print(f"Error importing record_and_process: {e}")
    sys.exit(1)

try:
    from process_sessions import process_session_pipeline
except ImportError as e:
    print(f"Error importing process_sessions: {e}")
    sys.exit(1)

try:
    from user_description_manager import update_user_description
except ImportError as e:
    print(f"Error importing user_description_manager: {e}")
    sys.exit(1)


def get_user_input(prompt: str, default: Optional[str] = None) -> str:
    """Get user input with optional default value."""
    if default:
        response = input(f"{prompt} [{default}]: ").strip()
        return response if response else default
    else:
        while True:
            response = input(f"{prompt}: ").strip()
            if response:
                return response
            print("Please enter a value.")


def record_session(user_id: str) -> str:
    """
    Record a new session for the given user.
    
    Args:
        user_id: User identifier
        
    Returns:
        Path to the session directory
    """
    print("\n" + "="*60)
    print("STEP 1: Recording Session")
    print("="*60)
    print(f"User: {user_id}")
    print("Starting recording...")
    print("Press Ctrl+C to stop recording.")
    print()
    
    # Set user ID in environment
    os.environ["USER_ID"] = user_id
    
    try:
        session_dir = run_recording()
        print(f"\n✓ Recording complete!")
        print(f"  Session directory: {session_dir}")
        return session_dir
    except KeyboardInterrupt:
        print("\nRecording cancelled by user")
        raise
    except Exception as e:
        print(f"Error during recording: {e}")
        import traceback
        traceback.print_exc()
        raise


def process_session_images(
    session_dir: str,
    api_key: Optional[str] = None,
    model: str = "grok-2-vision-1212",
    detail: str = "high"
) -> Dict[str, Any]:
    """
    Process session images to determine relevance and generate descriptions.
    
    This step:
    1. Analyzes images to determine relevance (motion detection)
    2. Uses vision + LLMs to generate semantic descriptions
    
    Args:
        session_dir: Path to session directory
        api_key: xAI API key (or set XAI_API_KEY or GROK_API_KEY env var)
        model: Grok model to use
        detail: Image detail level
        
    Returns:
        Dictionary with processing results
    """
    print("\n" + "="*60)
    print("STEP 2: Analyzing Images for Relevance")
    print("="*60)
    
    # Step 2a: Detect motion checkpoints (determine relevant frames)
    try:
        print("\nDetecting motion checkpoints to identify relevant frames...")
        checkpoint_results = detect_motion_checkpoints(session_dir)
        print("✓ Motion checkpoint detection complete")
    except Exception as e:
        print(f"Warning: Motion checkpoint detection failed: {e}")
        print("Continuing with all frames...")
        checkpoint_results = None
    
    # Step 2b: Generate semantic descriptions using vision + LLMs
    print("\nGenerating semantic descriptions using vision + LLMs...")
    try:
        descriptions_result = process_session_with_checkpoints(
            session_dir=session_dir,
            api_key=api_key,
            model=model,
            detail=detail,
            only_flagged=True  # Only process flagged/relevant frames
        )
        print("✓ Semantic description generation complete")
        return descriptions_result
    except Exception as e:
        print(f"Error during description generation: {e}")
        import traceback
        traceback.print_exc()
        raise


def process_full_pipeline(
    session_dir: str,
    output_dir: str = "output",
    grok_api_key: Optional[str] = None,
    openai_api_key: Optional[str] = None
) -> Dict[str, Any]:
    """
    Run the full processing pipeline:
    1. Align frames with actions
    2. Generate frame descriptions
    3. Group into trajectories
    4. Generate task descriptions
    5. Update user descriptions and embeddings
    
    Args:
        session_dir: Path to session directory
        output_dir: Output directory
        grok_api_key: Grok API key for vision processing
        openai_api_key: OpenAI API key for embeddings
        
    Returns:
        Dictionary with pipeline results
    """
    print("\n" + "="*60)
    print("STEP 3: Full Processing Pipeline")
    print("="*60)
    
    # Extract data directory from session directory
    data_dir = os.path.dirname(session_dir)
    
    # Set API keys in environment if provided
    if grok_api_key:
        os.environ["GROK_API_KEY"] = grok_api_key
        os.environ["XAI_API_KEY"] = grok_api_key
    if openai_api_key:
        os.environ["OPENAI_API_KEY"] = openai_api_key
    
    try:
        process_session_pipeline(
            data_dir=data_dir,
            output_dir=output_dir,
            grok_api_key=grok_api_key,
            skip_alignment=False,
            skip_semanticization=False,
            skip_grouping=False,
            skip_task_descriptions=False,
            skip_user_descriptions=False,
            skip_existing=False
        )
        print("\n✓ Full pipeline processing complete")
        return {"status": "success", "output_dir": output_dir}
    except Exception as e:
        print(f"Error during pipeline processing: {e}")
        import traceback
        traceback.print_exc()
        raise


def update_expert_embedding(
    user_id: str,
    session_dir: str,
    output_dir: str = "output",
    openai_api_key: Optional[str] = None
) -> Dict[str, Any]:
    """
    Update or create embedding for the expert/user.
    
    Args:
        user_id: User identifier
        session_dir: Path to session directory
        output_dir: Output directory
        openai_api_key: OpenAI API key for embeddings
        
    Returns:
        Updated user data dictionary
    """
    print("\n" + "="*60)
    print("STEP 4: Updating Expert Embedding")
    print("="*60)
    
    # Set API key in environment if provided
    if openai_api_key:
        os.environ["OPENAI_API_KEY"] = openai_api_key
    
    # Load session data
    session_name = os.path.basename(session_dir)
    
    # Try to load descriptions from the session
    descriptions_file = os.path.join(session_dir, "descriptions.json")
    session_data = {
        "session_name": session_name,
        "descriptions": []
    }
    
    if os.path.exists(descriptions_file):
        with open(descriptions_file, "r") as f:
            session_data["descriptions"] = json.load(f)
    
    # Also try to load from trajectories if available
    trajectories_file = os.path.join(output_dir, "trajectories_with_tasks.jsonl")
    if os.path.exists(trajectories_file):
        # Extract tasks for this user from trajectories
        tasks = []
        with open(trajectories_file, "r") as f:
            for line in f:
                if line.strip():
                    traj = json.loads(line)
                    frame_path = traj.get("frames", [""])[0] if traj.get("frames") else ""
                    if user_id in frame_path or user_id in traj.get("session", ""):
                        task_desc = traj.get("task_description", "")
                        if task_desc and task_desc != "No description":
                            tasks.append({
                                "task_description": task_desc,
                                "trajectory_id": traj.get("trajectory_id"),
                                "duration": traj.get("duration", 0)
                            })
        if tasks:
            session_data["tasks"] = tasks
    
    try:
        user_data = update_user_description(
            user_id=user_id,
            session_data=session_data,
            output_dir=output_dir,
            api_key=openai_api_key
        )
        print(f"\n✓ Expert embedding updated!")
        print(f"  User: {user_id}")
        print(f"  Description: {user_data.get('description', 'N/A')}")
        print(f"  Sessions: {user_data.get('num_sessions', 0)}")
        return user_data
    except Exception as e:
        print(f"Warning: Failed to update expert embedding: {e}")
        print("This may be due to missing OPENAI_API_KEY")
        return {}


def main():
    """Main entry point for the recording interface."""
    parser = argparse.ArgumentParser(
        description="Simple interface for recording and processing user sessions",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Interactive mode (prompts for user name)
  python record_interface.py

  # Non-interactive mode
  python record_interface.py --user john_doe --skip-recording --session-dir data/john_doe_session_001

  # Record and process only (skip full pipeline)
  python record_interface.py --user john_doe --skip-full-pipeline
        """
    )
    
    parser.add_argument(
        "--user",
        default=None,
        help="User ID (if not provided, will prompt)"
    )
    parser.add_argument(
        "--session-dir",
        default=None,
        help="Path to existing session directory (skip recording if provided)"
    )
    parser.add_argument(
        "--skip-recording",
        action="store_true",
        help="Skip recording step (requires --session-dir)"
    )
    parser.add_argument(
        "--skip-image-analysis",
        action="store_true",
        help="Skip image analysis and semantic description generation"
    )
    parser.add_argument(
        "--skip-full-pipeline",
        action="store_true",
        help="Skip full processing pipeline (alignment, trajectories, etc.)"
    )
    parser.add_argument(
        "--skip-embedding",
        action="store_true",
        help="Skip expert embedding update"
    )
    parser.add_argument(
        "--grok-api-key",
        default=None,
        help="Grok API key (or set GROK_API_KEY or XAI_API_KEY env var)"
    )
    parser.add_argument(
        "--openai-api-key",
        default=None,
        help="OpenAI API key (or set OPENAI_API_KEY env var)"
    )
    parser.add_argument(
        "--model",
        default="grok-2-vision-1212",
        help="Grok model to use (default: grok-2-vision-1212)"
    )
    parser.add_argument(
        "--detail",
        default="high",
        choices=["low", "high", "auto"],
        help="Image detail level (default: high)"
    )
    parser.add_argument(
        "--output-dir",
        default="output",
        help="Output directory (default: output)"
    )
    
    args = parser.parse_args()
    
    # Get user ID
    if args.user:
        user_id = args.user
    else:
        user_id = get_user_input("Enter user name")
    
    print("\n" + "="*60)
    print("Recording Interface")
    print("="*60)
    print(f"User: {user_id}")
    print()
    
    # Step 1: Record session (unless skipped or session dir provided)
    if args.session_dir:
        session_dir = os.path.abspath(args.session_dir)
        print(f"Using existing session directory: {session_dir}")
    elif args.skip_recording:
        print("Error: --skip-recording requires --session-dir")
        return 1
    else:
        try:
            session_dir = record_session(user_id)
        except KeyboardInterrupt:
            print("\nRecording cancelled")
            return 1
        except Exception as e:
            print(f"Recording failed: {e}")
            return 1
    
    # Step 2: Analyze images and generate semantic descriptions
    if not args.skip_image_analysis:
        try:
            process_session_images(
                session_dir=session_dir,
                api_key=args.grok_api_key,
                model=args.model,
                detail=args.detail
            )
        except Exception as e:
            print(f"Image analysis failed: {e}")
            # Continue anyway
            pass
    
    # Step 3: Run full processing pipeline
    if not args.skip_full_pipeline:
        try:
            process_full_pipeline(
                session_dir=session_dir,
                output_dir=args.output_dir,
                grok_api_key=args.grok_api_key,
                openai_api_key=args.openai_api_key
            )
        except Exception as e:
            print(f"Full pipeline processing failed: {e}")
            # Continue anyway
            pass
    
    # Step 4: Update expert embedding
    if not args.skip_embedding:
        try:
            update_expert_embedding(
                user_id=user_id,
                session_dir=session_dir,
                output_dir=args.output_dir,
                openai_api_key=args.openai_api_key
            )
        except Exception as e:
            print(f"Embedding update failed: {e}")
            # Continue anyway
            pass
    
    print("\n" + "="*60)
    print("PROCESSING COMPLETE!")
    print("="*60)
    print(f"Session directory: {session_dir}")
    print(f"Output directory: {args.output_dir}")
    print()
    
    return 0


if __name__ == "__main__":
    exit(main())
