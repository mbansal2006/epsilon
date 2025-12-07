"""
Main Auto-Labeling Execution Script

Processes aligned frame-action pairs and generates semantic labels using Qwen.
Supports checkpointing and resume capability.
"""

import os
import json
import argparse
from pathlib import Path
from tqdm import tqdm
import time

from prompts import get_prompt_for_action
from qwen_labeler import create_labeler


def load_aligned_pairs(input_file: str) -> list:
    """Load aligned pairs from JSONL file."""
    pairs = []
    with open(input_file, "r") as f:
        for line in f:
            if line.strip():
                pairs.append(json.loads(line))
    return pairs


def save_labeled(output_file: str, labeled_data: dict):
    """Append labeled data to JSONL file."""
    with open(output_file, "a") as f:
        f.write(json.dumps(labeled_data) + "\n")


def load_existing_labels(output_file: str) -> set:
    """Load already labeled frame paths to skip."""
    existing = set()
    if os.path.exists(output_file):
        with open(output_file, "r") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    existing.add(data["frame_path"])
    return existing


def process_pair(pair: dict, labeler, output_file: str, retry_on_error: bool = True) -> bool:
    """Process a single frame-action pair. Returns True if successful."""
    frame_path = pair["frame_path"]
    
    # Check if file exists
    if not os.path.exists(frame_path):
        print(f"  Warning: Frame not found: {frame_path}")
        return False
    
    # Get prompt
    prompt = get_prompt_for_action(pair["raw_action"])
    
    # Label with Qwen
    try:
        semantic_action = labeler.label(frame_path, prompt)
        
        # Create labeled data
        labeled_data = {
            "frame_path": frame_path,
            "frame_idx": pair["frame_idx"],
            "raw_action": pair["raw_action"],
            "semantic_action": semantic_action,
            "next_frame_path": pair.get("next_frame_path"),
            "session": pair.get("session")
        }
        
        # Save
        save_labeled(output_file, labeled_data)
        return True
        
    except Exception as e:
        if retry_on_error:
            print(f"  Error labeling {frame_path}: {e}")
            print(f"  Retrying...")
            time.sleep(2)
            try:
                semantic_action = labeler.label(frame_path, prompt)
                labeled_data = {
                    "frame_path": frame_path,
                    "frame_idx": pair["frame_idx"],
                    "raw_action": pair["raw_action"],
                    "semantic_action": semantic_action,
                    "next_frame_path": pair.get("next_frame_path"),
                    "session": pair.get("session")
                }
                save_labeled(output_file, labeled_data)
                return True
            except Exception as e2:
                print(f"  Failed after retry: {e2}")
                return False
        else:
            print(f"  Error labeling {frame_path}: {e}")
            return False


def run_labeling(
    input_file: str,
    output_file: str,
    use_api: bool = True,
    api_key: str = None,
    max_samples: int = None,
    checkpoint_interval: int = 100,
    resume: bool = True,
    start_from: int = 0
):
    """Run labeling on aligned pairs."""
    
    # Load aligned pairs
    print(f"Loading aligned pairs from {input_file}...")
    pairs = load_aligned_pairs(input_file)
    print(f"Loaded {len(pairs)} pairs")
    
    # Limit samples if specified
    if max_samples:
        pairs = pairs[:max_samples]
        print(f"Limited to {max_samples} samples")
    
    # Create labeler
    print(f"Creating labeler (use_api={use_api})...")
    labeler = create_labeler(use_api=use_api, api_key=api_key)
    
    # Load existing labels if resuming
    existing = set()
    if resume:
        existing = load_existing_labels(output_file)
        print(f"Found {len(existing)} already labeled frames")
    
    # Filter out already processed
    pairs_to_process = [p for p in pairs if p["frame_path"] not in existing]
    print(f"Processing {len(pairs_to_process)} new pairs")
    
    if start_from > 0:
        pairs_to_process = pairs_to_process[start_from:]
        print(f"Starting from index {start_from}")
    
    # Process pairs
    successful = 0
    failed = 0
    
    print("\nStarting labeling...")
    for i, pair in enumerate(tqdm(pairs_to_process, desc="Labeling")):
        success = process_pair(pair, labeler, output_file, retry_on_error=True)
        
        if success:
            successful += 1
        else:
            failed += 1
        
        # Checkpoint
        if (i + 1) % checkpoint_interval == 0:
            print(f"\nCheckpoint: {i + 1}/{len(pairs_to_process)} processed")
            print(f"  Successful: {successful}, Failed: {failed}")
    
    print(f"\nCompleted!")
    print(f"  Successful: {successful}")
    print(f"  Failed: {failed}")
    print(f"  Output saved to: {output_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run auto-labeling with Qwen")
    parser.add_argument("--input_file", required=True, help="Input JSONL file with aligned pairs")
    parser.add_argument("--output_file", required=True, help="Output JSONL file for labeled data")
    parser.add_argument("--use_api", action="store_true", help="Use Qwen API")
    parser.add_argument("--use_local", action="store_true", default=True, help="Use local Qwen model (default)")
    parser.add_argument("--api_key", default=None, help="Qwen API key (or set QWEN_API_KEY env var)")
    parser.add_argument("--max_samples", type=int, default=None, help="Limit number of samples (for testing)")
    parser.add_argument("--checkpoint_interval", type=int, default=100, help="Checkpoint every N samples")
    parser.add_argument("--no_resume", action="store_true", help="Don't resume (reprocess all)")
    parser.add_argument("--start_from", type=int, default=0, help="Start from index N")
    
    args = parser.parse_args()
    
    use_api = args.use_api  # Default to local model
    
    run_labeling(
        input_file=args.input_file,
        output_file=args.output_file,
        use_api=use_api,
        api_key=args.api_key,
        max_samples=args.max_samples,
        checkpoint_interval=args.checkpoint_interval,
        resume=not args.no_resume,
        start_from=args.start_from
    )
