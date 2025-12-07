#!/usr/bin/env python3
"""
Generate semantic descriptions for flagged frames using Grok's vision model.

This script processes flagged frames and generates descriptions of what happened
between the last 3 frames (i.e., frames N-3, N-2, N-1, N where N is the flagged frame).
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


def get_frame_path(session_dir: str, frame_id: int) -> str:
    """
    Get the path to a frame image given its ID.
    
    Args:
        session_dir: Path to session directory
        frame_id: Frame ID (0-indexed)
        
    Returns:
        Path to frame image file
    """
    frame_filename = f"{frame_id:04d}.png"
    return os.path.join(session_dir, "frames", frame_filename)


def describe_frame_sequence(
    client: Client,
    frame_paths: List[str],
    frame_ids: List[int],
    flagged_frame_id: int,
    model: str = "grok-2-vision-1212",
    detail: str = "high",
    max_retries: int = 3
) -> str:
    """
    Generate a semantic description for a sequence of frames using Grok Vision.
    
    Args:
        client: xAI SDK client
        frame_paths: List of paths to frame images
        frame_ids: List of frame IDs corresponding to frame_paths
        flagged_frame_id: The flagged frame ID (N)
        model: Grok model to use
        detail: Image detail level ("low", "high", "auto")
        max_retries: Maximum number of retries on failure
        
    Returns:
        Natural language description of what happened
    """
    # Verify all frames exist
    for i, frame_path in enumerate(frame_paths):
        if not os.path.exists(frame_path):
            return f"Error: Frame not found: {frame_path}"
    
    num_frames = len(frame_paths)
    
    # Build the prompt
    prompt = (
        "You are an expert UI/UX analyst analyzing a sequence of screenshots from a user's work session.\n\n"
        f"Below are {num_frames} consecutive frames captured at 4 FPS (0.25 seconds apart). "
        f"The last frame (frame {flagged_frame_id}) was flagged as significant.\n\n"
        "Your job: Describe in clear, chronological natural language what changed between these frames, "
        "what actions the user likely took, and what happened on screen. "
        "Focus on the progression from the first frame to the last flagged frame.\n\n"
        "Provide a concise but detailed description (2-4 sentences) of what happened during this frame sequence."
    )
    
    # Encode all images
    encoded_images = [encode_image(fp) for fp in frame_paths]
    
    # Build content with images and text using xai_sdk helpers
    content_parts = []
    for i, (img_url, frame_id) in enumerate(zip(encoded_images, frame_ids)):
        if frame_id == flagged_frame_id:
            content_parts.append(image(img_url, detail=detail))
            content_parts.append(f"→ Frame {frame_id} (FLAGGED): Final frame in sequence")
        else:
            content_parts.append(image(img_url, detail=detail))
            content_parts.append(f"← Frame {frame_id}: Frame {i+1} of {num_frames}")
    
    content_parts.append(prompt)
    
    # Call API with retries
    for attempt in range(max_retries):
        try:
            chat = client.chat.create(model=model)
            chat.append(user(*content_parts))
            response = chat.sample()
            return response.content.strip()
        except Exception as e:
            if attempt == max_retries - 1:
                raise RuntimeError(f"Failed to get description after {max_retries} attempts: {e}")
            print(f"  Retry {attempt + 1}/{max_retries}: {e}")
            time.sleep(2 ** attempt)  # Exponential backoff
    
    raise RuntimeError("Failed after all retries")


def process_flagged_frames(
    session_dir: str,
    api_key: Optional[str] = None,
    model: str = "grok-2-vision-1212",
    detail: str = "high",
    output_file: Optional[str] = None
) -> Dict[str, Any]:
    """
    Process flagged frames and generate semantic descriptions.
    
    Args:
        session_dir: Path to session directory (e.g., "data/mahirbansal_session_001")
        api_key: xAI API key (or set XAI_API_KEY or GROK_API_KEY env var)
        model: Grok model to use
        detail: Image detail level
        output_file: Optional path to save results (default: session_dir/descriptions.json)
        
    Returns:
        Dictionary with descriptions for each flagged frame
    """
    session_dir = os.path.abspath(session_dir)
    
    # Load flagged frames
    flags_file = os.path.join(session_dir, "frame_flags.json")
    if not os.path.exists(flags_file):
        raise FileNotFoundError(f"Frame flags file not found: {flags_file}")
    
    with open(flags_file, "r") as f:
        flags_data = json.load(f)
    
    flagged_frame_ids = flags_data.get("flagged_frame_ids", [])
    if not flagged_frame_ids:
        print(f"No flagged frames found in {flags_file}")
        return {}
    
    # Initialize client
    api_key = api_key or os.getenv("XAI_API_KEY") or os.getenv("GROK_API_KEY")
    if not api_key:
        raise ValueError("XAI_API_KEY or GROK_API_KEY not found. Set environment variable or pass api_key parameter.")
    
    client = Client(api_key=api_key)
    
    # Process each flagged frame
    descriptions = []
    print(f"Processing {len(flagged_frame_ids)} flagged frames...")
    
    for flagged_frame_id in tqdm(flagged_frame_ids, desc="Generating descriptions"):
        try:
            # Get the last 3 frames before the flagged frame (so frames N-3, N-2, N-1, N)
            frame_ids = []
            for offset in range(-3, 1):  # -3, -2, -1, 0
                frame_id = flagged_frame_id + offset
                if frame_id >= 0:  # Only include non-negative frame IDs
                    frame_ids.append(frame_id)
            
            # Skip if we don't have enough frames (e.g., flagged frame is < 3)
            if len(frame_ids) < 2:
                descriptions.append({
                    "flagged_frame_id": flagged_frame_id,
                    "frame_ids": frame_ids,
                    "description": f"Skipped: Not enough frames (need at least 2, got {len(frame_ids)})",
                    "error": "insufficient_frames"
                })
                continue
            
            # Get frame paths
            frame_paths = [get_frame_path(session_dir, fid) for fid in frame_ids]
            
            # Generate description
            description = describe_frame_sequence(
                client=client,
                frame_paths=frame_paths,
                frame_ids=frame_ids,
                flagged_frame_id=flagged_frame_id,
                model=model,
                detail=detail
            )
            
            # Create result entry
            result = {
                "flagged_frame_id": flagged_frame_id,
                "frame_ids": frame_ids,
                "frame_paths": [os.path.relpath(fp, session_dir) for fp in frame_paths],
                "description": description
            }
            descriptions.append(result)
            
            # Small delay to avoid rate limiting
            time.sleep(0.5)
            
        except Exception as e:
            print(f"\nError processing flagged frame {flagged_frame_id}: {e}")
            descriptions.append({
                "flagged_frame_id": flagged_frame_id,
                "frame_ids": frame_ids if 'frame_ids' in locals() else [],
                "description": f"Error: {str(e)}",
                "error": str(e)
            })
    
    # Save results
    output_file = output_file or os.path.join(session_dir, "descriptions.json")
    with open(output_file, "w") as f:
        json.dump(descriptions, f, indent=2)
    
    print(f"\nSaved descriptions to: {output_file}")
    success_count = len([d for d in descriptions if not d.get('description', '').startswith('Error') and not d.get('description', '').startswith('Skipped')])
    print(f"Successfully processed {success_count}/{len(descriptions)} flagged frames")
    
    return {"descriptions": descriptions, "output_file": output_file}


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Generate semantic descriptions for flagged frames using Grok Vision"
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
        process_flagged_frames(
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
