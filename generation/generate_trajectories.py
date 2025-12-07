"""
Generate RL Trajectories using Fine-Tuned Qwen Model

Uses fine-tuned model to generate action sequences from starting frames.
"""

import os
import json
import argparse
import torch
from transformers import Qwen2VLForConditionalGeneration, AutoProcessor
from peft import PeftModel
from qwen_vl_utils import process_vision_info
from PIL import Image


def load_fine_tuned_model(base_model_name: str, adapter_path: str, use_4bit: bool = True):
    """Load fine-tuned model with LoRA adapters."""
    print(f"Loading base model: {base_model_name}")
    
    if use_4bit:
        from transformers import BitsAndBytesConfig
        quantization_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_compute_dtype=torch.bfloat16
        )
        model = Qwen2VLForConditionalGeneration.from_pretrained(
            base_model_name,
            quantization_config=quantization_config,
            device_map="auto",
            torch_dtype=torch.bfloat16,
            trust_remote_code=True
        )
    else:
        model = Qwen2VLForConditionalGeneration.from_pretrained(
            base_model_name,
            device_map="auto",
            torch_dtype=torch.bfloat16,
            trust_remote_code=True
        )
    
    # Load LoRA adapters
    print(f"Loading LoRA adapters from {adapter_path}")
    model = PeftModel.from_pretrained(model, adapter_path)
    model.eval()
    
    processor = AutoProcessor.from_pretrained(base_model_name)
    
    return model, processor


def generate_action(model, processor, image_path: str, prompt: str = None):
    """Generate action for a single frame."""
    if prompt is None:
        prompt = """Analyze this UI screenshot and determine what action should be performed.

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
    
    # Load image
    image = Image.open(image_path).convert("RGB")
    
    # Prepare messages
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image", "image": image_path},
                {"type": "text", "text": prompt}
            ]
        }
    ]
    
    # Process
    text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    image_inputs, video_inputs = process_vision_info(messages)
    
    inputs = processor(
        text=[text],
        images=image_inputs,
        videos=video_inputs,
        padding=True,
        return_tensors="pt"
    ).to(model.device)
    
    # Generate
    with torch.no_grad():
        generated_ids = model.generate(
            **inputs,
            max_new_tokens=500,
            do_sample=True,
            temperature=0.7,
            top_p=0.9
        )
    
    generated_ids_trimmed = [
        out_ids[len(in_ids):] for in_ids, out_ids in zip(inputs.input_ids, generated_ids)
    ]
    
    response_text = processor.batch_decode(
        generated_ids_trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
    )[0]
    
    # Parse JSON
    import re
    json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(0))
        except:
            pass
    
    return {"error": "Failed to parse JSON", "raw_response": response_text}


def generate_trajectory(
    model,
    processor,
    starting_frame: str,
    max_steps: int = 10,
    next_frame_fn=None  # Function to get next frame after action
):
    """Generate a trajectory of actions."""
    trajectory = {
        "frames": [],
        "actions": [],
        "rewards": []
    }
    
    current_frame = starting_frame
    
    for step in range(max_steps):
        if not os.path.exists(current_frame):
            break
        
        # Generate action
        action = generate_action(model, processor, current_frame)
        
        trajectory["frames"].append(current_frame)
        trajectory["actions"].append(action)
        trajectory["rewards"].append(0.0)  # Placeholder, assign rewards later
        
        # Get next frame (if function provided)
        if next_frame_fn:
            current_frame = next_frame_fn(current_frame, action)
        else:
            # Default: assume frames are numbered sequentially
            base_dir = os.path.dirname(current_frame)
            frame_name = os.path.basename(current_frame)
            frame_idx = int(os.path.splitext(frame_name)[0])
            next_frame = os.path.join(base_dir, f"{frame_idx + 1:04d}.png")
            if os.path.exists(next_frame):
                current_frame = next_frame
            else:
                break
    
    return trajectory


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate RL trajectories")
    parser.add_argument("--base_model", default="Qwen/Qwen2.5-VL-72B-Instruct", help="Base model name")
    parser.add_argument("--adapter_path", required=True, help="Path to LoRA adapters")
    parser.add_argument("--starting_frame", required=True, help="Starting frame path")
    parser.add_argument("--output_file", required=True, help="Output JSON file")
    parser.add_argument("--max_steps", type=int, default=10, help="Max trajectory length")
    parser.add_argument("--use_4bit", action="store_true", default=True, help="Use 4-bit quantization")
    
    args = parser.parse_args()
    
    # Load model
    model, processor = load_fine_tuned_model(args.base_model, args.adapter_path, use_4bit=args.use_4bit)
    
    # Generate trajectory
    print(f"Generating trajectory from {args.starting_frame}...")
    trajectory = generate_trajectory(model, processor, args.starting_frame, max_steps=args.max_steps)
    
    # Save
    with open(args.output_file, "w") as f:
        json.dump(trajectory, f, indent=2)
    
    print(f"Generated trajectory with {len(trajectory['actions'])} steps")
    print(f"Saved to {args.output_file}")
