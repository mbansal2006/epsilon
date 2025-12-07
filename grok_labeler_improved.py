"""
Improved Grok Labeler - Chunk-Level Task Descriptions

Fixes granularity problem by focusing on visual progression and accomplishments,
not individual action lists.
"""

import os
import json
import time
import re
import base64
from typing import Dict, Any, Optional, List

# Load .env file if it exists
env_file = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_file):
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ[key.strip()] = value.strip()


class GrokLabelerImproved:
    """Improved labeler that generates accomplishment-focused task descriptions."""
    
    def __init__(self, api_key: Optional[str] = None, api_base: Optional[str] = None):
        self.api_key = api_key or os.getenv("GROK_API_KEY")
        self.api_base = api_base or os.getenv("GROK_API_BASE", "https://api.x.ai/v1")
        
        if not self.api_key:
            raise ValueError("Grok API key required. Set GROK_API_KEY environment variable or pass api_key.")
        
        try:
            from openai import OpenAI
            self.client = OpenAI(
                api_key=self.api_key,
                base_url=self.api_base
            )
        except ImportError:
            raise ImportError("Install openai: pip install openai")
    
    def _encode_image(self, image_path: str) -> str:
        """Encode image to base64."""
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    
    def summarize_chunk(
        self, 
        chunk: Dict[str, Any], 
        max_retries: int = 3,
        use_middle_frame: bool = False
    ) -> str:
        """
        Generate task description for a chunk using visual progression.
        
        KEY DIFFERENCE: Focuses on visual changes (start → end), NOT action lists.
        This prevents granular descriptions like "user clicked X, typed Y".
        
        Args:
            chunk: Dict with frames, duration_minutes, start_frame, end_frame, etc.
            max_retries: Number of retries on failure
            use_middle_frame: Include middle frame if chunk is very long (>1000 frames)
        
        Returns:
            Task description string (e.g., "User edited Dockerfile and fixed build errors")
        """
        frames = chunk.get("frames", [])
        if not frames:
            return "No frames in chunk"
        
        # Use minimal frames: start + end (always), middle (conditionally)
        start_frame = frames[0]
        end_frame = frames[-1]
        
        representative_frames = [start_frame, end_frame]
        
        # Only add middle frame if chunk is very long
        if use_middle_frame and len(frames) > 1000:
            middle_idx = len(frames) // 2
            representative_frames.insert(1, frames[middle_idx])
        
        prompt = self._create_chunk_description_prompt(chunk, len(frames))
        
        # Build content with images
        content = []
        for i, frame_path in enumerate(representative_frames):
            if os.path.exists(frame_path):
                image_data = self._encode_image(frame_path)
                frame_label = ["Task start", "Task completion"][i] if len(representative_frames) == 2 else \
                             ["Task start", "Task progress", "Task completion"][i]
                
                content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{image_data}"
                    }
                })
                # Add label as text before image
                if i == 0:
                    content.append({
                        "type": "text",
                        "text": f"Frame {i+1} ({frame_label}):"
                    })
        
        content.append({
            "type": "text",
            "text": prompt
        })
        
        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model="grok-2-vision-1212",
                    messages=[
                        {
                            "role": "user",
                            "content": content
                        }
                    ],
                    max_tokens=200
                )
                
                return response.choices[0].message.content.strip()
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                print(f"  Retry {attempt + 1}/{max_retries}: {e}")
                time.sleep(2 ** attempt)
        
        raise RuntimeError("Failed after all retries")
    
    def _create_chunk_description_prompt(self, chunk: Dict[str, Any], frame_count: int) -> str:
        """
        Create prompt for chunk description.
        
        KEY: No action lists! Focuses on visual progression and accomplishments.
        """
        duration = chunk.get("duration_minutes", 0)
        start_frame = chunk.get("start_frame", "unknown")
        end_frame = chunk.get("end_frame", "unknown")
        
        prompt = f"""Analyze this work chunk from a user's session.

Chunk Overview:
- Duration: {duration:.1f} minutes
- Frame range: {start_frame} to {end_frame}
- Total frames: {frame_count}

Visual Progression:
The frames show the progression from task start to task completion. Analyze what changed visually between the start and end frames.

Based on the visual changes between these frames, describe what the user accomplished in 1-2 sentences suitable for a work log.

Focus on:
- What was the goal?
- What was accomplished?
- What changed between start and end?

CRITICAL: DO NOT list individual actions like "clicked button" or "typed text". 
Describe the high-level task and what was accomplished, not the individual UI interactions.

Good examples:
- "User edited Dockerfile configuration and resolved build errors"
- "User reviewed pull requests and approved changes"
- "User debugged authentication issue and updated API credentials"
- "User wrote documentation for new feature and committed changes"
- "User filled out contact form and submitted it"

Bad examples (avoid these):
- "User clicked submit button, typed email address, clicked settings link"
- "User performed actions: clicked button, typed text, clicked link"
- "User interacted with form elements: clicked submit, entered email"
- Listing individual UI interactions

Task description:"""
        
        return prompt
    
    def summarize_chunk_with_context(
        self,
        chunk: Dict[str, Any],
        previous_chunk_description: Optional[str] = None,
        max_retries: int = 3
    ) -> str:
        """
        Generate task description with context from previous chunk.
        
        Useful for understanding task relationships and avoiding redundant descriptions.
        """
        frames = chunk.get("frames", [])
        if not frames:
            return "No frames in chunk"
        
        start_frame = frames[0]
        end_frame = frames[-1]
        
        prompt = self._create_chunk_description_prompt(chunk, len(frames))
        
        # Add context if available
        if previous_chunk_description:
            prompt = f"""Previous task: {previous_chunk_description}

Current chunk:
{prompt}

Is this a continuation of the previous task or a new task? If new, describe it. If continuation, describe how it relates."""
        
        content = [
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/png;base64,{self._encode_image(start_frame)}"
                }
            },
            {
                "type": "text",
                "text": "Start frame:"
            },
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/png;base64,{self._encode_image(end_frame)}"
                }
            },
            {
                "type": "text",
                "text": "End frame:"
            },
            {
                "type": "text",
                "text": prompt
            }
        ]
        
        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model="grok-2-vision-1212",
                    messages=[
                        {
                            "role": "user",
                            "content": content
                        }
                    ],
                    max_tokens=200
                )
                
                return response.choices[0].message.content.strip()
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                print(f"  Retry {attempt + 1}/{max_retries}: {e}")
                time.sleep(2 ** attempt)
        
        raise RuntimeError("Failed after all retries")


# Backward compatibility: can still use old method if needed
def create_improved_prompt_for_trajectory(trajectory: Dict[str, Any]) -> str:
    """
    Create improved prompt for trajectory that doesn't list individual actions.
    
    Use this instead of the action-list-based prompt in grok_labeler.py
    """
    frames = trajectory.get("frames", [])
    duration = trajectory.get("duration", 0) / 60.0  # Convert to minutes
    num_actions = trajectory.get("num_actions", 0)
    
    # Optionally use semantic intents as high-level context (not action list)
    semantic_actions = trajectory.get("semantic_actions", [])
    intent_patterns = []
    if semantic_actions:
        # Extract unique intent categories (not individual actions)
        intents = set()
        for action in semantic_actions[:20]:  # Sample first 20
            intent = action.get("intent", "")
            if intent:
                # Extract category (e.g., "submit_form" -> "form_submission")
                intent_category = intent.split("_")[0] if "_" in intent else intent
                intents.add(intent_category)
        
        if intents:
            intent_patterns = list(intents)[:3]  # Top 3 categories
    
    prompt = f"""Analyze this work sequence from a user's session.

Sequence Overview:
- Duration: {duration:.1f} minutes
- Total actions: {num_actions}
- Total frames: {len(frames)}

The frames show the progression from start to completion. Analyze what changed visually.

Based on the visual progression, describe what the user accomplished in 1-2 sentences suitable for a work log.

Focus on what was accomplished, not individual actions.

DO NOT list actions like "clicked button" or "typed text". Describe the high-level task.

Task description:"""
    
    return prompt
