"""
Prepare Training Dataset for Qwen Fine-Tuning

Converts semantic actions (from Phase 1) into Qwen chat format for instruction-tuning.
"""

import os
import json
import argparse
from pathlib import Path
from typing import List, Dict, Any
import random


def load_labeled_data(input_file: str) -> List[Dict[str, Any]]:
    """Load labeled data from JSONL file."""
    data = []
    with open(input_file, "r") as f:
        for line in f:
            if line.strip():
                data.append(json.loads(line))
    return data


def semantic_action_to_json_string(semantic_action: Dict[str, Any]) -> str:
    """Convert semantic action dict to JSON string."""
    # Create clean JSON structure
    action_json = {
        "action_type": semantic_action.get("element_type", "unknown"),
        "target_element": {
            "type": semantic_action.get("element_type"),
            "text": semantic_action.get("element_text"),
            "bounding_box": semantic_action.get("bounding_box"),
            "role": semantic_action.get("role")
        },
        "intent": semantic_action.get("intent"),
        "confidence": semantic_action.get("confidence", 0.0)
    }
    
    # Add raw action info if available
    if "raw_action" in semantic_action:
        raw = semantic_action["raw_action"]
        if raw.get("type") == "TYPE":
            action_json["input_text"] = raw.get("text")
    
    return json.dumps(action_json, ensure_ascii=False)


def create_qwen_chat_example(labeled_item: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert labeled item to Qwen chat format.
    
    Qwen2.5-VL uses a specific chat format:
    {
        "conversations": [
            {
                "from": "user",
                "value": [
                    {"type": "image", "image": "path/to/image.png"},
                    {"type": "text", "text": "What action should be performed?"}
                ]
            },
            {
                "from": "assistant",
                "value": "{JSON action}"
            }
        ]
    }
    """
    frame_path = labeled_item["frame_path"]
    semantic_action = labeled_item["semantic_action"]
    
    # Create user message
    user_prompt = """Analyze this UI screenshot and determine what action should be performed.

Return your answer as a JSON object with this exact schema:
{
    "action_type": "button" | "input_field" | "link" | etc.,
    "target_element": {
        "type": "button",
        "text": "Submit",
        "bounding_box": [x_min, y_min, x_max, y_max],
        "role": "submit_button"
    },
    "intent": "submit_form",
    "confidence": 0.95
}"""
    
    # Create assistant response (JSON string)
    assistant_response = semantic_action_to_json_string(semantic_action)
    
    # Create chat format
    chat_example = {
        "conversations": [
            {
                "from": "user",
                "value": [
                    {
                        "type": "image",
                        "image": frame_path  # Relative path
                    },
                    {
                        "type": "text",
                        "text": user_prompt
                    }
                ]
            },
            {
                "from": "assistant",
                "value": assistant_response
            }
        ],
        "metadata": {
            "frame_path": frame_path,
            "frame_idx": labeled_item.get("frame_idx"),
            "session": labeled_item.get("session")
        }
    }
    
    return chat_example


def create_multi_turn_example(labeled_items: List[Dict[str, Any]], max_length: int = 5) -> Dict[str, Any]:
    """
    Create multi-turn conversation example from sequence of actions.
    Useful for trajectory learning.
    """
    if len(labeled_items) > max_length:
        labeled_items = labeled_items[:max_length]
    
    conversations = []
    
    for i, item in enumerate(labeled_items):
        frame_path = item["frame_path"]
        semantic_action = item["semantic_action"]
        
        # User message
        if i == 0:
            user_text = "Analyze this UI screenshot sequence and determine the actions performed. Return each action as JSON."
        else:
            user_text = "What is the next action?"
        
        conversations.append({
            "from": "user",
            "value": [
                {"type": "image", "image": frame_path},
                {"type": "text", "text": user_text}
            ]
        })
        
        # Assistant response
        assistant_response = semantic_action_to_json_string(semantic_action)
        conversations.append({
            "from": "assistant",
            "value": assistant_response
        })
    
    return {
        "conversations": conversations,
        "metadata": {
            "session": labeled_items[0].get("session") if labeled_items else None,
            "num_turns": len(labeled_items)
        }
    }


def prepare_training_dataset(
    input_file: str,
    output_dir: str,
    train_split: float = 0.8,
    val_split: float = 0.1,
    test_split: float = 0.1,
    create_multi_turn: bool = False,
    multi_turn_length: int = 5
):
    """Prepare training dataset from labeled data."""
    os.makedirs(output_dir, exist_ok=True)
    
    # Load labeled data
    print(f"Loading labeled data from {input_file}...")
    labeled_data = load_labeled_data(input_file)
    print(f"Loaded {len(labeled_data)} labeled samples")
    
    # Filter valid samples (has semantic_action)
    valid_data = [
        item for item in labeled_data
        if item.get("semantic_action") and item.get("semantic_action").get("confidence", 0) > 0.5
    ]
    print(f"Filtered to {len(valid_data)} valid samples (confidence > 0.5)")
    
    # Shuffle
    random.seed(42)
    random.shuffle(valid_data)
    
    # Split
    total = len(valid_data)
    train_end = int(total * train_split)
    val_end = train_end + int(total * val_split)
    
    train_data = valid_data[:train_end]
    val_data = valid_data[train_end:val_end]
    test_data = valid_data[val_end:]
    
    print(f"\nSplits:")
    print(f"  Train: {len(train_data)}")
    print(f"  Val: {len(val_data)}")
    print(f"  Test: {len(test_data)}")
    
    # Convert to Qwen chat format
    print("\nConverting to Qwen chat format...")
    
    def convert_batch(data, output_file, is_multi_turn=False):
        with open(output_file, "w") as f:
            if is_multi_turn:
                # Group by session for multi-turn
                sessions = {}
                for item in data:
                    session = item.get("session", "default")
                    if session not in sessions:
                        sessions[session] = []
                    sessions[session].append(item)
                
                # Create multi-turn examples
                for session_items in sessions.values():
                    if len(session_items) >= 2:
                        example = create_multi_turn_example(session_items, max_length=multi_turn_length)
                        f.write(json.dumps(example, ensure_ascii=False) + "\n")
            else:
                # Single-turn examples
                for item in data:
                    example = create_qwen_chat_example(item)
                    f.write(json.dumps(example, ensure_ascii=False) + "\n")
    
    # Create single-turn datasets
    convert_batch(train_data, os.path.join(output_dir, "train.jsonl"), is_multi_turn=False)
    convert_batch(val_data, os.path.join(output_dir, "val.jsonl"), is_multi_turn=False)
    convert_batch(test_data, os.path.join(output_dir, "test.jsonl"), is_multi_turn=False)
    
    if create_multi_turn:
        # Create multi-turn datasets
        convert_batch(train_data, os.path.join(output_dir, "train_multi_turn.jsonl"), is_multi_turn=True)
        convert_batch(val_data, os.path.join(output_dir, "val_multi_turn.jsonl"), is_multi_turn=True)
    
    print(f"\nSaved datasets to {output_dir}/")
    print(f"  - train.jsonl ({len(train_data)} examples)")
    print(f"  - val.jsonl ({len(val_data)} examples)")
    print(f"  - test.jsonl ({len(test_data)} examples)")
    if create_multi_turn:
        print(f"  - train_multi_turn.jsonl")
        print(f"  - val_multi_turn.jsonl")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Prepare training dataset for Qwen fine-tuning")
    parser.add_argument("--input_file", required=True, help="Input JSONL file with labeled data")
    parser.add_argument("--output_dir", required=True, help="Output directory for training datasets")
    parser.add_argument("--train_split", type=float, default=0.8, help="Train split ratio")
    parser.add_argument("--val_split", type=float, default=0.1, help="Val split ratio")
    parser.add_argument("--test_split", type=float, default=0.1, help="Test split ratio")
    parser.add_argument("--create_multi_turn", action="store_true", help="Also create multi-turn datasets")
    parser.add_argument("--multi_turn_length", type=int, default=5, help="Max length for multi-turn sequences")
    
    args = parser.parse_args()
    
    prepare_training_dataset(
        args.input_file,
        args.output_dir,
        train_split=args.train_split,
        val_split=args.val_split,
        test_split=args.test_split,
        create_multi_turn=args.create_multi_turn,
        multi_turn_length=args.multi_turn_length
    )
