"""
Dataset Class for Qwen Fine-Tuning

Handles loading Qwen chat format data and image preprocessing.
"""

import os
import json
from typing import Dict, List, Any, Optional
from PIL import Image
import torch
from torch.utils.data import Dataset


class QwenUIDataset(Dataset):
    """Dataset for Qwen UI agent fine-tuning."""
    
    def __init__(
        self,
        data_file: str,
        processor,
        image_dir: Optional[str] = None,
        max_length: int = 2048
    ):
        """
        Args:
            data_file: Path to JSONL file with chat format examples
            processor: Qwen processor (from AutoProcessor)
            image_dir: Base directory for images (if paths are relative)
            max_length: Maximum sequence length
        """
        self.processor = processor
        self.image_dir = image_dir
        self.max_length = max_length
        
        # Load data
        self.examples = []
        with open(data_file, "r") as f:
            for line in f:
                if line.strip():
                    self.examples.append(json.loads(line))
        
        print(f"Loaded {len(self.examples)} examples from {data_file}")
    
    def __len__(self):
        return len(self.examples)
    
    def __getitem__(self, idx):
        example = self.examples[idx]
        conversations = example["conversations"]
        
        # Process images and text
        images = []
        texts = []
        
        for msg in conversations:
            if msg["from"] == "user":
                # Process user message (may contain images)
                for content in msg["value"]:
                    if content["type"] == "image":
                        image_path = content["image"]
                        if self.image_dir and not os.path.isabs(image_path):
                            image_path = os.path.join(self.image_dir, image_path)
                        
                        # Load and process image
                        image = Image.open(image_path).convert("RGB")
                        images.append(image)
                    elif content["type"] == "text":
                        texts.append(content["text"])
            elif msg["from"] == "assistant":
                # Assistant response (text only)
                texts.append(msg["value"])
        
        # Apply chat template
        # Qwen processor handles the chat formatting
        from qwen_vl_utils import process_vision_info
        
        # Prepare messages for processor
        messages = []
        img_idx = 0
        for msg in conversations:
            if msg["from"] == "user":
                user_content = []
                for content in msg["value"]:
                    if content["type"] == "image":
                        user_content.append({"type": "image", "image": images[img_idx]})
                        img_idx += 1
                    elif content["type"] == "text":
                        user_content.append({"type": "text", "text": content["text"]})
                messages.append({"role": "user", "content": user_content})
            else:
                messages.append({"role": "assistant", "content": msg["value"]})
        
        # Process with Qwen processor
        text = self.processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=False
        )
        
        image_inputs, video_inputs = process_vision_info(messages)
        
        inputs = self.processor(
            text=[text],
            images=image_inputs if image_inputs else None,
            videos=video_inputs if video_inputs else None,
            padding=True,
            return_tensors="pt",
            max_length=self.max_length,
            truncation=True
        )
        
        # Only return input_ids for labels (assistant tokens)
        # We'll mask user tokens in the loss function
        labels = inputs["input_ids"].clone()
        
        return {
            "input_ids": inputs["input_ids"].squeeze(0),
            "attention_mask": inputs["attention_mask"].squeeze(0),
            "labels": labels.squeeze(0),
            "pixel_values": inputs.get("pixel_values"),
            "image_grid_thw": inputs.get("image_grid_thw")
        }


def collate_fn(batch):
    """Collate function for DataLoader."""
    # Pad sequences
    max_len = max(item["input_ids"].shape[0] for item in batch)
    
    input_ids = []
    attention_mask = []
    labels = []
    
    for item in batch:
        seq_len = item["input_ids"].shape[0]
        pad_len = max_len - seq_len
        
        input_ids.append(torch.cat([item["input_ids"], torch.zeros(pad_len, dtype=torch.long)]))
        attention_mask.append(torch.cat([item["attention_mask"], torch.zeros(pad_len, dtype=torch.long)]))
        labels.append(torch.cat([item["labels"], torch.full((pad_len,), -100, dtype=torch.long)]))
    
    return {
        "input_ids": torch.stack(input_ids),
        "attention_mask": torch.stack(attention_mask),
        "labels": torch.stack(labels),
        "pixel_values": [item.get("pixel_values") for item in batch if item.get("pixel_values") is not None],
        "image_grid_thw": [item.get("image_grid_thw") for item in batch if item.get("image_grid_thw") is not None]
    }
