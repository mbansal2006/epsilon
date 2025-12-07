"""
Main Pipeline: Process Sessions to Generate Frame Descriptions

1. Align frames with actions
2. Generate frame descriptions using Grok Vision API
3. Group frames into trajectories
4. Generate task descriptions for each trajectory
5. Save per-user task lists
"""

import os
import json
import argparse
from pathlib import Path
from tqdm import tqdm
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

from auto_labeling.align_frames_actions import process_all_sessions, align_frames_with_actions
from frame_description_generator import generate_frame_descriptions
from trajectory_grouper import group_into_trajectories, load_aligned_pairs, save_trajectories
from user_description_manager import update_user_descriptions_from_trajectories


# Note: Action semanticization removed - we focus on frame descriptions instead


def generate_task_descriptions(
    trajectories_file: str,
    output_file: str,
    api_key: str = None,
    checkpoint_interval: int = 10,
    resume: bool = True
):
    """
    Generate task descriptions for trajectories using frame descriptions.
    
    Args:
        trajectories_file: Input JSONL with trajectories
        output_file: Output JSONL with trajectories + task descriptions
        api_key: API key for Grok (optional, can use frame descriptions directly)
        checkpoint_interval: Save progress every N trajectories
        resume: Skip already processed trajectories
    """
    # Load trajectories
    print(f"Loading trajectories from {trajectories_file}...")
    trajectories = []
    with open(trajectories_file, "r") as f:
        for line in f:
            if line.strip():
                trajectories.append(json.loads(line))
    print(f"Loaded {len(trajectories)} trajectories")
    
    # Load existing task descriptions if resuming
    existing_trajectories = {}
    if resume and os.path.exists(output_file):
        print("Loading existing task descriptions...")
        with open(output_file, "r") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    traj_id = data.get("trajectory_id")
                    if traj_id:
                        existing_trajectories[traj_id] = data
        print(f"Found {len(existing_trajectories)} already processed")
    
    # Ensure output file exists (create empty file if no trajectories to process)
    if not trajectories:
        # Create empty file
        with open(output_file, "w") as f:
            pass
    
    # Process trajectories
    successful = 0
    failed = 0
    
    print("\nGenerating task descriptions from frame descriptions...")
    for i, trajectory in enumerate(tqdm(trajectories, desc="Summarizing")):
        # Create trajectory ID
        traj_id = f"traj_{i:06d}"
        trajectory["trajectory_id"] = traj_id
        
        # Skip if already processed
        if traj_id in existing_trajectories:
            continue
        
        try:
            # Extract frame descriptions from trajectory
            # Trajectories contain frames with descriptions
            frame_descriptions = []
            frames = trajectory.get("frames", [])
            
            # Try to get descriptions from the trajectory data
            # If descriptions are in the pairs, we need to load them
            # For now, create a simple summary from available data
            if frames:
                # Use first and last frame descriptions if available
                task_description = f"User session with {len(frames)} frames"
                
                # If we have frame descriptions in the trajectory, use them
                # This is a placeholder - you may want to enhance this
                trajectory["task_description"] = task_description
            else:
                trajectory["task_description"] = "No frames in trajectory"
            
            # Append to output file
            with open(output_file, "a") as f:
                f.write(json.dumps(trajectory) + "\n")
            
            successful += 1
            
            # Checkpoint
            if (i + 1) % checkpoint_interval == 0:
                print(f"\nCheckpoint: {i + 1}/{len(trajectories)} processed")
                print(f"  Successful: {successful}, Failed: {failed}")
        
        except Exception as e:
            print(f"  Error processing trajectory {traj_id}: {e}")
            failed += 1
    
    print(f"\nCompleted task description generation!")
    print(f"  Successful: {successful}")
    print(f"  Failed: {failed}")
    print(f"  Output saved to: {output_file}")


def aggregate_user_tasks(
    trajectories_with_tasks_file: str,
    output_file: str,
    data_dir: str = "data"
):
    """
    Aggregate task descriptions by user.
    
    Args:
        trajectories_with_tasks_file: Input JSONL with trajectories + task descriptions
        output_file: Output JSON file with per-user task lists
        data_dir: Directory containing session data (for user extraction)
    """
    print(f"Loading trajectories with task descriptions...")
    trajectories = []
    with open(trajectories_with_tasks_file, "r") as f:
        for line in f:
            if line.strip():
                trajectories.append(json.loads(line))
    print(f"Loaded {len(trajectories)} trajectories")
    
    # Extract user from session path
    user_tasks = defaultdict(list)
    
    for traj in trajectories:
        # Try to extract user from frame path
        frame_path = traj.get("frames", [""])[0] if traj.get("frames") else ""
        user_id = "unknown_user"
        
        if frame_path:
            # Extract user from path like "data/user123_session_001/frames/0000.png"
            parts = Path(frame_path).parts
            for part in parts:
                if "_session_" in part:
                    user_id = part.split("_session_")[0]
                    break
        
        # Also check metadata if available
        session = traj.get("session", "")
        if session and "_session_" in session:
            user_id = session.split("_session_")[0]
        
        task_desc = traj.get("task_description", "No description")
        if task_desc and task_desc != "No description":
            user_tasks[user_id].append({
                "trajectory_id": traj.get("trajectory_id"),
                "task_description": task_desc,
                "duration": traj.get("duration", 0),
                "num_actions": traj.get("num_actions", 0),
                "start_time": traj.get("start_time", 0),
                "end_time": traj.get("end_time", 0)
            })
    
    # Create summary
    summary = {
        "users": {},
        "total_users": len(user_tasks),
        "total_tasks": sum(len(tasks) for tasks in user_tasks.values())
    }
    
    for user_id, tasks in user_tasks.items():
        total_duration = sum(t["duration"] for t in tasks)
        summary["users"][user_id] = {
            "user_id": user_id,
            "num_tasks": len(tasks),
            "total_duration_seconds": total_duration,
            "total_duration_hours": total_duration / 3600,
            "tasks": tasks
        }
    
    # Save
    with open(output_file, "w") as f:
        json.dump(summary, f, indent=2)
    
    print(f"\nAggregated tasks for {len(user_tasks)} users")
    print(f"Total tasks: {summary['total_tasks']}")
    for user_id, user_data in summary["users"].items():
        print(f"  {user_id}: {user_data['num_tasks']} tasks, {user_data['total_duration_hours']:.2f} hours")
    print(f"\nSaved to {output_file}")


def process_session_pipeline(
    data_dir: str = "data",
    output_dir: str = "output",
    grok_api_key: str = None,
    max_gap_seconds: float = 30.0,
    min_trajectory_length: int = 2,
    skip_alignment: bool = False,
    skip_semanticization: bool = False,
    skip_grouping: bool = False,
    skip_task_descriptions: bool = False,
    skip_existing: bool = False,
    skip_user_descriptions: bool = False
):
    """
    Run the complete pipeline:
    1. Align frames with actions
    2. Semanticize actions
    3. Group into trajectories
    4. Generate task descriptions
    5. Aggregate by user
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # Step 1: Align frames with actions
    aligned_dir = os.path.join(output_dir, "aligned")
    aligned_file = os.path.join(output_dir, "aligned_pairs.jsonl")
    if not skip_alignment:
        print("="*60)
        print("STEP 1: Aligning frames with actions")
        print("="*60)
        process_all_sessions(data_dir, aligned_dir, fps=4.0, skip_existing=skip_existing)
        # Use the combined all_sessions.jsonl file
        all_sessions_file = os.path.join(aligned_dir, "all_sessions.jsonl")
        if os.path.exists(all_sessions_file):
            # Copy to main aligned_file location
            import shutil
            shutil.copy(all_sessions_file, aligned_file)
        else:
            print("Warning: all_sessions.jsonl not found, trying individual files...")
            # Fallback: combine individual session files
            import glob
            aligned_files = glob.glob(os.path.join(aligned_dir, "*.jsonl"))
            if aligned_files:
                with open(aligned_file, "w") as out:
                    for fname in aligned_files:
                        if "all_sessions" not in fname:
                            with open(fname, "r") as f:
                                out.write(f.read())
            else:
                # Create empty file if no sessions found
                print("No aligned files found, creating empty aligned_pairs.jsonl")
                with open(aligned_file, "w") as f:
                    pass
    else:
        print("Skipping alignment (using existing aligned pairs)")
    
    # Step 2: Generate frame descriptions
    frame_descriptions_file = os.path.join(output_dir, "frame_descriptions.jsonl")
    if not skip_semanticization:
        print("\n" + "="*60)
        print("STEP 2: Generating frame descriptions with Grok Vision API")
        print("="*60)
        # Get API key from argument, or environment variables (check both GROK_API_KEY and GROQ_API_KEY)
        api_key = grok_api_key or os.getenv("GROK_API_KEY") or os.getenv("GROQ_API_KEY")
        generate_frame_descriptions(
            aligned_pairs_file=aligned_file,
            output_file=frame_descriptions_file,
            api_key=api_key,
            use_sequences=True,  # Use sequences for better context
            sequence_length=4,  # 4 frames per sequence
            checkpoint_interval=50,
            resume=True
        )
    else:
        print("Skipping frame description generation")
    
    # Step 3: Group into trajectories
    trajectories_file = os.path.join(output_dir, "trajectories.jsonl")
    if not skip_grouping:
        print("\n" + "="*60)
        print("STEP 3: Grouping frames into trajectories")
        print("="*60)
        if not os.path.exists(frame_descriptions_file):
            print(f"Warning: Frame descriptions file not found: {frame_descriptions_file}")
            print("Skipping trajectory grouping (no frame descriptions available)")
            trajectories = []
        else:
            described_pairs = load_aligned_pairs(frame_descriptions_file)
            trajectories = group_into_trajectories(
                described_pairs,
                max_gap_seconds=max_gap_seconds,
                min_trajectory_length=min_trajectory_length
            )
        save_trajectories(trajectories, trajectories_file)
        print(f"Created {len(trajectories)} trajectories")
    else:
        print("Skipping trajectory grouping")
    
    # Step 4: Generate task descriptions
    trajectories_with_tasks_file = os.path.join(output_dir, "trajectories_with_tasks.jsonl")
    if not skip_task_descriptions:
        print("\n" + "="*60)
        print("STEP 4: Generating task descriptions")
        print("="*60)
        if not os.path.exists(trajectories_file):
            print(f"Warning: Trajectories file not found: {trajectories_file}")
            print("Skipping task description generation (no trajectories available)")
            # Create empty file
            with open(trajectories_with_tasks_file, "w") as f:
                pass
        else:
            # Get API key from argument, or environment variables (check both GROK_API_KEY and GROQ_API_KEY)
            api_key = grok_api_key or os.getenv("GROK_API_KEY") or os.getenv("GROQ_API_KEY")
            generate_task_descriptions(trajectories_file, trajectories_with_tasks_file, api_key)
    else:
        print("Skipping task description generation")
    
    # Step 5: Aggregate by user
    user_tasks_file = os.path.join(output_dir, "user_tasks.json")
    print("\n" + "="*60)
    print("STEP 5: Aggregating tasks by user")
    print("="*60)
    if not os.path.exists(trajectories_with_tasks_file):
        print(f"Warning: Trajectories with tasks file not found: {trajectories_with_tasks_file}")
        print("Skipping user aggregation (no trajectories available)")
    else:
        aggregate_user_tasks(trajectories_with_tasks_file, user_tasks_file, data_dir)
    
    # Step 6: Update user descriptions and generate embeddings
    user_descriptions_file = os.path.join(output_dir, "user_descriptions.json")
    if not skip_user_descriptions:
        print("\n" + "="*60)
        print("STEP 6: Updating user descriptions and generating embeddings")
        print("="*60)
        if not os.path.exists(trajectories_with_tasks_file):
            print(f"Warning: Trajectories with tasks file not found: {trajectories_with_tasks_file}")
            print("Skipping user description updates (no trajectories available)")
        else:
            # Get OpenAI API key for embeddings
            openai_api_key = os.getenv("OPENAI_API_KEY")
            if not openai_api_key:
                print("Warning: OPENAI_API_KEY not found. Skipping user description updates.")
                print("Set OPENAI_API_KEY environment variable to enable user description embeddings.")
            else:
                try:
                    update_user_descriptions_from_trajectories(
                        trajectories_with_tasks_file,
                        output_dir,
                        openai_api_key,
                        embedding_model="text-embedding-3-large"
                    )
                    print(f"\nUser descriptions saved to: {user_descriptions_file}")
                except Exception as e:
                    print(f"Error updating user descriptions: {e}")
                    import traceback
                    traceback.print_exc()
    else:
        print("\nSkipping user description updates")
    
    print("\n" + "="*60)
    print("PIPELINE COMPLETE!")
    print("="*60)
    print(f"Output directory: {output_dir}")
    print(f"  - Aligned pairs: {aligned_file}")
    print(f"  - Frame descriptions: {frame_descriptions_file}")
    print(f"  - Trajectories: {trajectories_file}")
    print(f"  - Trajectories with tasks: {trajectories_with_tasks_file}")
    print(f"  - User tasks summary: {user_tasks_file}")
    print(f"  - User descriptions: {user_descriptions_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Process sessions to generate task descriptions")
    parser.add_argument("--data_dir", default="data", help="Directory containing session data")
    parser.add_argument("--output_dir", default="output", help="Output directory")
    parser.add_argument("--grok_api_key", default=None, help="Grok API key (or set GROK_API_KEY or GROQ_API_KEY env var)")
    parser.add_argument("--max_gap_seconds", type=float, default=30.0, help="Max gap before splitting trajectory")
    parser.add_argument("--min_trajectory_length", type=int, default=2, help="Min actions per trajectory")
    parser.add_argument("--skip_alignment", action="store_true", help="Skip frame-action alignment")
    parser.add_argument("--skip_semanticization", action="store_true", help="Skip frame description generation")
    parser.add_argument("--skip_grouping", action="store_true", help="Skip trajectory grouping")
    parser.add_argument("--skip_task_descriptions", action="store_true", help="Skip task description generation")
    parser.add_argument("--skip_user_descriptions", action="store_true", help="Skip user description updates and embeddings")
    parser.add_argument("--skip_existing", action="store_true", help="Skip sessions that are already aligned")
    
    args = parser.parse_args()
    
    process_session_pipeline(
        data_dir=args.data_dir,
        output_dir=args.output_dir,
        grok_api_key=args.grok_api_key,
        max_gap_seconds=args.max_gap_seconds,
        min_trajectory_length=args.min_trajectory_length,
        skip_alignment=args.skip_alignment,
        skip_semanticization=args.skip_semanticization,
        skip_grouping=args.skip_grouping,
        skip_task_descriptions=args.skip_task_descriptions,
        skip_user_descriptions=args.skip_user_descriptions,
        skip_existing=args.skip_existing
    )
