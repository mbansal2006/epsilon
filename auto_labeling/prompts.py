"""
Prompt Templates for Qwen Auto-Labeling

Designs prompts that ask Qwen to identify UI elements from screenshots
and raw action coordinates.
"""

from typing import Dict, Any


def get_click_prompt(action: Dict[str, Any]) -> str:
    """Generate prompt for CLICK action."""
    x = action.get("x")
    y = action.get("y")
    
    prompt = f"""You are analyzing a UI screenshot where a user performed a click action.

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
- confidence should be between 0.0 and 1.0
"""
    return prompt


def get_type_prompt(action: Dict[str, Any]) -> str:
    """Generate prompt for TYPE action."""
    x = action.get("x")
    y = action.get("y")
    text = action.get("text", "")
    
    prompt = f"""You are analyzing a UI screenshot where a user typed text.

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
- confidence should be between 0.0 and 1.0
"""
    return prompt


def get_scroll_prompt(action: Dict[str, Any]) -> str:
    """Generate prompt for SCROLL action."""
    x = action.get("x")
    y = action.get("y")
    direction = action.get("direction", "down")
    
    prompt = f"""You are analyzing a UI screenshot where a user performed a scroll action.

Action performed: SCROLL {direction} at coordinates ({x}, {y})

Please identify:
1. What scrollable element/area was scrolled (scrollable container, list, page, etc.)
2. The bounding box of that scrollable area [x_min, y_min, x_max, y_max] in pixel coordinates
3. The semantic role (e.g., scrollable_list, scrollable_page, scrollable_container, etc.)
4. The intended interaction (what the user was trying to view/navigate to)

Return your answer as a JSON object with this exact schema:
{{
    "element_type": "scrollable_container",
    "element_text": null,
    "bounding_box": [x_min, y_min, x_max, y_max],
    "role": "scrollable_list",
    "intent": "scroll_to_content",
    "confidence": 0.90
}}

Important:
- bounding_box must be [x_min, y_min, x_max, y_max] where coordinates are integers
- element_text can be null for scroll actions
- confidence should be between 0.0 and 1.0
"""
    return prompt


def get_prompt_for_action(action: Dict[str, Any]) -> str:
    """Get appropriate prompt based on action type."""
    action_type = action.get("type", "").upper()
    
    if action_type == "CLICK":
        return get_click_prompt(action)
    elif action_type == "TYPE":
        return get_type_prompt(action)
    elif action_type == "SCROLL":
        return get_scroll_prompt(action)
    else:
        # Default to click prompt
        return get_click_prompt(action)


# JSON Schema for validation
SEMANTIC_ACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "element_type": {"type": "string"},
        "element_text": {"type": ["string", "null"]},
        "bounding_box": {
            "type": "array",
            "items": {"type": "integer"},
            "minItems": 4,
            "maxItems": 4
        },
        "role": {"type": "string"},
        "intent": {"type": "string"},
        "confidence": {
            "type": "number",
            "minimum": 0.0,
            "maximum": 1.0
        }
    },
    "required": ["element_type", "bounding_box", "role", "intent", "confidence"]
}
