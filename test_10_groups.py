#!/usr/bin/env python3
"""
Quick test script for semantic descriptions.
Tests the describe_action_group function on a limited number of groups.
"""
import os
import json
import sys
from generate_semantic_descriptions import describe_action_group
from xai_sdk import Client

session_dir = sys.argv[1] if len(sys.argv) > 1 else "data/mahirbansal_session_002"
max_groups = int(sys.argv[2]) if len(sys.argv) > 2 else 10

# Load .env file if it exists
env_file = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_file):
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ[key.strip()] = value.strip()

# Load grouped actions
with open(f"{session_dir}/actions_with_images_grouped.json") as f:
    groups = json.load(f)

# Get API key
api_key = os.getenv("XAI_API_KEY") or os.getenv("GROK_API_KEY")
if not api_key:
    print("Error: API key not set")
    sys.exit(1)

client = Client(api_key=api_key)

# Test first N groups
for i, group in enumerate(groups[:max_groups]):
    print(f"\n{'='*60}")
    print(f"Group {i+1}/{min(max_groups, len(groups))}")
    print(f"Before: {group['before_image']}")
    print(f"After: {group['after_image']}")
    print(f"Actions: {len(group['actions'])}")
    
    try:
        desc = describe_action_group(client, group, session_dir)
        print(f"\nDescription:\n{desc}\n")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
