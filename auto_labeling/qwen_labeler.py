"""
Qwen Labeler - Wrapper for Qwen API and Local Model

Supports both Qwen API (recommended) and local Qwen model for auto-labeling.
"""

import os
import json
import time
import re
from typing import Dict, Any, Optional, List
from PIL import Image
import base64
from io import BytesIO


class QwenLabeler:
    """Base class for Qwen labeling."""
    
    def __init__(self, model_name: str = "qwen2.5-vl-72b-instruct"):
        self.model_name = model_name
    
    def label(self, image_path: str, prompt: str) -> Dict[str, Any]:
        """Label a single image with prompt. Returns semantic action dict."""
        raise NotImplementedError


class QwenAPILabeler(QwenLabeler):
    """Labeler using Qwen API (no local installation needed)."""
    
    def __init__(self, api_key: Optional[str] = None, api_base: Optional[str] = None, **kwargs):
        super().__init__(**kwargs)
        self.api_key = api_key or os.getenv("QWEN_API_KEY")
        self.api_base = api_base or os.getenv("QWEN_API_BASE", "https://api.dashscope.aliyuncs.com/v1")
        
        if not self.api_key:
            raise ValueError("Qwen API key required. Set QWEN_API_KEY environment variable or pass api_key.")
        
        # Try importing dashscope (Qwen's official SDK)
        try:
            import dashscope
            self.dashscope = dashscope
            self.dashscope.api_key = self.api_key
            self.use_dashscope = True
        except ImportError:
            # Fallback to OpenAI-compatible API
            try:
                from openai import OpenAI
                self.client = OpenAI(
                    api_key=self.api_key,
                    base_url=self.api_base
                )
                self.use_dashscope = False
            except ImportError:
                raise ImportError("Install dashscope (pip install dashscope) or openai (pip install openai)")
    
    def _encode_image(self, image_path: str) -> str:
        """Encode image to base64."""
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    
    def label(self, image_path: str, prompt: str, max_retries: int = 3) -> Dict[str, Any]:
        """Label using Qwen API."""
        for attempt in range(max_retries):
            try:
                if self.use_dashscope:
                    return self._label_with_dashscope(image_path, prompt)
                else:
                    return self._label_with_openai_api(image_path, prompt)
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                print(f"  Retry {attempt + 1}/{max_retries}: {e}")
                time.sleep(2 ** attempt)  # Exponential backoff
        
        raise RuntimeError("Failed after all retries")
    
    def _label_with_dashscope(self, image_path: str, prompt: str) -> Dict[str, Any]:
        """Label using DashScope SDK."""
        from dashscope import MultiModalConversation
        
        with open(image_path, "rb") as f:
            image_data = f.read()
        
        messages = [
            {
                "role": "user",
                "content": [
                    {"image": f"file://{image_path}"},
                    {"text": prompt}
                ]
            }
        ]
        
        response = MultiModalConversation.call(
            model=self.model_name,
            messages=messages
        )
        
        if response.status_code != 200:
            raise RuntimeError(f"API error: {response.message}")
        
        text = response.output.choices[0].message.content
        return self._parse_json_response(text)
    
    def _label_with_openai_api(self, image_path: str, prompt: str) -> Dict[str, Any]:
        """Label using OpenAI-compatible API."""
        import base64
        
        with open(image_path, "rb") as f:
            image_data = base64.b64encode(f.read()).decode("utf-8")
        
        response = self.client.chat.completions.create(
            model=self.model_name,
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


class QwenLocalLabeler(QwenLabeler):
    """Labeler using local Qwen model (requires GPU)."""
    
    def __init__(self, model_path: Optional[str] = None, device: str = "cuda", **kwargs):
        super().__init__(**kwargs)
        self.device = device
        self.model_path = model_path or f"Qwen/{self.model_name}"
        
        # Lazy loading
        self.model = None
        self.processor = None
        self.tokenizer = None
    
    def _load_model(self):
        """Lazy load model."""
        if self.model is not None:
            return
        
        try:
            from transformers import Qwen2VLForConditionalGeneration, AutoProcessor
            from qwen_vl_utils import process_vision_info
            
            print(f"Loading Qwen model from {self.model_path}...")
            self.model = Qwen2VLForConditionalGeneration.from_pretrained(
                self.model_path,
                torch_dtype="auto",
                device_map="auto"
            )
            self.processor = AutoProcessor.from_pretrained(self.model_path)
            print("Model loaded successfully")
        except ImportError:
            raise ImportError(
                "Install transformers and qwen-vl-utils:\n"
                "pip install transformers qwen-vl-utils"
            )
    
    def label(self, image_path: str, prompt: str) -> Dict[str, Any]:
        """Label using local Qwen model."""
        self._load_model()
        
        from qwen_vl_utils import process_vision_info
        
        # Load and process image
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
        text = self.processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        image_inputs, video_inputs = process_vision_info(messages)
        
        inputs = self.processor(
            text=[text],
            images=image_inputs,
            videos=video_inputs,
            padding=True,
            return_tensors="pt"
        ).to(self.device)
        
        # Generate
        import torch
        with torch.no_grad():
            generated_ids = self.model.generate(**inputs, max_new_tokens=500)
        
        generated_ids_trimmed = [
            out_ids[len(in_ids):] for in_ids, out_ids in zip(inputs.input_ids, generated_ids)
        ]
        
        response_text = self.processor.batch_decode(
            generated_ids_trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
        )[0]
        
        return self._parse_json_response(response_text)
    
    def _parse_json_response(self, text: str) -> Dict[str, Any]:
        """Parse JSON from model response."""
        # Same as API version
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_match:
            text = json_match.group(1)
        else:
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                text = json_match.group(0)
        
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse JSON: {e}\nResponse: {text}")


def create_labeler(use_api: bool = True, **kwargs) -> QwenLabeler:
    """Factory function to create appropriate labeler."""
    if use_api:
        return QwenAPILabeler(**kwargs)
    else:
        return QwenLocalLabeler(**kwargs)
