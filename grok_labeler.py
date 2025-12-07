"""
Grok Vision API Labeler

Wrapper for Grok Vision API to semanticize UI actions from screenshots.
"""

import os
import json
import time
import re
import base64
from typing import Dict, Any, Optional
from PIL import Image
from io import BytesIO

# Load .env file if it exists
env_file = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_file):
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ[key.strip()] = value.strip()


class GrokLabeler:
    """Labeler using Grok Vision API."""
    
    def __init__(self, api_key: Optional[str] = None, api_base: Optional[str] = None):
        # Check both GROK_API_KEY and GROQ_API_KEY for compatibility
        self.api_key = api_key or os.getenv("GROK_API_KEY") or os.getenv("GROQ_API_KEY")
        self.api_base = api_base or os.getenv("GROK_API_BASE", "https://api.x.ai/v1")
        
        if not self.api_key:
            raise ValueError("Grok API key required. Set GROK_API_KEY or GROQ_API_KEY environment variable or pass api_key.")
        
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
    
    def label_action(self, image_path: str, raw_action: Dict[str, Any], max_retries: int = 3) -> Dict[str, Any]:
        """
        Semanticize a raw action using Grok Vision API.
        
        Args:
            image_path: Path to screenshot
            raw_action: Raw action dict with type, x, y, timestamp, etc.
            max_retries: Number of retries on failure
        
        Returns:
            Semantic action dict with element_type, bounding_box, role, intent, etc.
        """
        prompt = self._create_action_prompt(raw_action)
        
        for attempt in range(max_retries):
            try:
                return self._call_grok_api(image_path, prompt)
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                print(f"  Retry {attempt + 1}/{max_retries}: {e}")
                time.sleep(2 ** attempt)  # Exponential backoff
        
        raise RuntimeError("Failed after all retries")
    
    def _create_action_prompt(self, raw_action: Dict[str, Any]) -> str:
        """Create prompt for semanticizing an action."""
        action_type = raw_action.get("type", "").upper()
        x = raw_action.get("x")
        y = raw_action.get("y")
        
        if action_type == "CLICK":
            prompt = f"""Analyze this UI screenshot where a user performed a click action.

Action performed: CLICK at coordinates ({x}, {y})

Please identify:
1. What UI element was clicked (button, text field, link, menu item, icon, etc.)
2. The bounding box of that element [x_min, y_min, x_max, y_max] in pixel coordinates
3. The text content of that element (if any)
4. The semantic role/type (e.g., submit_button, cancel_button, input_field, link, menu_item, icon_button, etc.)
5. The intended interaction (what the user was trying to accomplish)

Return your answer as a JSON object with this exact schema:
{{
    "element_type": "button",
    "element_text": "Submit",
    "bounding_box": [x_min, y_min, x_max, y_max],
    "role": "submit_button",
    "intent": "submit_form",
    "confidence": 0.95
}}

Important:
- bounding_box must be [x_min, y_min, x_max, y_max] where coordinates are integers
- If multiple elements overlap at the coordinates, choose the most specific/interactive one
- If no clear element exists (e.g., background click), set element_type to "background" and confidence to a low value
- confidence should be between 0.0 and 1.0"""
        
        elif action_type == "TYPE":
            text = raw_action.get("text", "")
            prompt = f"""Analyze this UI screenshot where a user typed text.

Action performed: TYPE at coordinates ({x}, {y})
Typed text: "{text}"

Please identify:
1. What text field/input was typed into
2. The bounding box of that input field [x_min, y_min, x_max, y_max] in pixel coordinates
3. The field's label/placeholder text (if visible)
4. The semantic role (e.g., email_field, password_field, search_field, text_input, etc.)
5. The intended interaction (what the user was trying to accomplish)

Return your answer as a JSON object with this exact schema:
{{
    "element_type": "input_field",
    "element_text": "Email",
    "bounding_box": [x_min, y_min, x_max, y_max],
    "role": "email_field",
    "intent": "enter_email",
    "confidence": 0.95
}}

Important:
- bounding_box must be [x_min, y_min, x_max, y_max] where coordinates are integers
- If coordinates are None, infer the input field from context (e.g., the active/focused field)
- confidence should be between 0.0 and 1.0"""
        
        else:
            # Default prompt
            prompt = f"""Analyze this UI screenshot where a user performed an action.

Action performed: {action_type} at coordinates ({x}, {y})

Please identify what UI element was interacted with and return as JSON:
{{
    "element_type": "button",
    "element_text": "Submit",
    "bounding_box": [x_min, y_min, x_max, y_max],
    "role": "submit_button",
    "intent": "submit_form",
    "confidence": 0.95
}}"""
        
        return prompt
    
    def _call_grok_api(self, image_path: str, prompt: str) -> Dict[str, Any]:
        """Call Grok Vision API."""
        # Encode image
        image_data = self._encode_image(image_path)
        
        # Call API
        response = self.client.chat.completions.create(
            model="grok-2-vision-1212",  # Grok Vision model
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image_data}"
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ],
            max_tokens=500
        )
        
        text = response.choices[0].message.content
        return self._parse_json_response(text)
    
    def _parse_json_response(self, text: str) -> Dict[str, Any]:
        """Parse JSON from model response."""
        # Try to extract JSON from markdown code blocks
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_match:
            text = json_match.group(1)
        else:
            # Try to find JSON object directly
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                text = json_match.group(0)
        
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse JSON: {e}\nResponse: {text}")
    
    def summarize_trajectory(self, trajectory: Dict[str, Any], max_retries: int = 3) -> str:
        """
        Generate a task description for a trajectory using Grok.
        
        Args:
            trajectory: Dict with frames, actions, semantic_actions, etc.
            max_retries: Number of retries on failure
        
        Returns:
            Task description string (e.g., "User filled out a contact form")
        """
        prompt = self._create_trajectory_summary_prompt(trajectory)
        
        # Use representative frames (first, middle, last)
        frames = trajectory.get("frames", [])
        if not frames:
            return "No frames in trajectory"
        
        representative_frames = []
        if len(frames) == 1:
            representative_frames = frames
        elif len(frames) <= 3:
            representative_frames = frames
        else:
            representative_frames = [frames[0], frames[len(frames)//2], frames[-1]]
        
        # Build content with multiple images
        content = []
        for frame_path in representative_frames:
            if os.path.exists(frame_path):
                image_data = self._encode_image(frame_path)
                content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{image_data}"
                    }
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
    
    def _create_trajectory_summary_prompt(self, trajectory: Dict[str, Any]) -> str:
        """Create prompt for summarizing a trajectory."""
        actions = trajectory.get("semantic_actions", [])
        
        # Build action summary
        action_summary = []
        for i, action in enumerate(actions[:10]):  # Limit to first 10 actions
            element_type = action.get("element_type", "unknown")
            role = action.get("role", "unknown")
            intent = action.get("intent", "unknown")
            element_text = action.get("element_text", "")
            
            action_desc = f"Action {i+1}: {intent}"
            if element_text:
                action_desc += f" on '{element_text}' ({element_type})"
            else:
                action_desc += f" on {element_type}"
            
            action_summary.append(action_desc)
        
        prompt = f"""Analyze this sequence of UI screenshots showing a user's workflow.

Actions performed:
{chr(10).join(action_summary)}

Based on the screenshots and actions, provide a concise task description (1-2 sentences) describing what the user was trying to accomplish.

Examples:
- "User filled out a contact form and submitted it"
- "User searched for documentation and read an article"
- "User navigated through a settings menu and updated preferences"
- "User composed and sent an email"

Task description:"""
        
        return prompt
