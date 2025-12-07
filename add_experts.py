#!/usr/bin/env python3
"""
Script to add experts to the database.
Can add experts from a JSON file or generate them using Grok.
"""

import os
import json
import sys
import argparse
from pathlib import Path
from typing import List, Dict, Any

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
    from xai_sdk.chat import user
    GROK_AVAILABLE = True
except ImportError:
    GROK_AVAILABLE = False
    print("Warning: xai-sdk not installed. Install with: pip install xai-sdk to use Grok generation.")


SAMPLE_DATA_PATH = os.path.join(os.path.dirname(__file__), 'data', 'sample_pipeline.json')


def load_existing_experts() -> List[Dict[str, Any]]:
    """Load existing experts from the database file."""
    if os.path.exists(SAMPLE_DATA_PATH):
        with open(SAMPLE_DATA_PATH, 'r') as f:
            return json.load(f)
    return []


def save_experts(experts: List[Dict[str, Any]]):
    """Save experts to the database file."""
    Path(SAMPLE_DATA_PATH).parent.mkdir(parents=True, exist_ok=True)
    with open(SAMPLE_DATA_PATH, 'w') as f:
        json.dump(experts, f, indent=2)


def generate_expert_with_grok(grok_client: Client, expert_num: int) -> Dict[str, Any]:
    """Generate a single expert profile using Grok."""
    prompt = f"""Generate a realistic expert profile for Expert {expert_num:02d} in a software development/technical work pipeline system.

The expert should have:
1. A realistic name (e.g., "Sarah Chen", "Marcus Rodriguez", "Priya Patel")
2. A type: either "Writer" (creates content/code) or "Reviewer" (reviews/validates work)
3. Programming languages they specialize in (2-5 languages from: Python, JavaScript, Java, Ruby, Go, Swift, SQL, R, C++, Excel, TypeScript, React, Node.js)
4. Average Handle Time (AHT) in minutes: a realistic value between 3.5 and 4.5 minutes
5. Work metrics:
   - claimed_count: number of tasks claimed (0-10)
   - completed_count: number of tasks completed (0-10)
   - signed_off_count: number of tasks signed off/reviewed (0-20)
6. A brief description of their typical workflow (1-2 sentences about what they do)
7. Sample tasks they typically work on (3-5 task descriptions based on their type and languages)

Return ONLY a JSON object with this exact structure:
{{
    "name": "Expert Name",
    "type": "Writer" or "Reviewer",
    "aht": 3.5-4.5,
    "languages": ["Language1", "Language2", ...],
    "claimed_count": 0-10,
    "completed_count": 0-10,
    "signed_off_count": 0-20,
    "description": "Brief description of their workflow",
    "sample_tasks": [
        "Task description 1",
        "Task description 2",
        ...
    ]
}}

Make each expert unique with different combinations of languages, work patterns, and specializations."""

    try:
        chat = grok_client.chat.create(model="grok-2-1212")
        chat.append(user(prompt))
        response = chat.sample()
        
        # Parse JSON from response
        content = response.content.strip()
        
        # Try to extract JSON from markdown code blocks
        import re
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
        if json_match:
            content = json_match.group(1)
        else:
            # Try to find JSON object directly
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                content = json_match.group(0)
        
        expert_data = json.loads(content)
        
        # Ensure all required fields exist
        expert_data.setdefault("name", f"Expert {expert_num:02d}")
        expert_data.setdefault("type", "Writer" if expert_num % 2 == 0 else "Reviewer")
        expert_data.setdefault("aht", 4.0)
        expert_data.setdefault("languages", ["Python", "JavaScript"])
        expert_data.setdefault("claimed_count", 5)
        expert_data.setdefault("completed_count", 5)
        expert_data.setdefault("signed_off_count", 5)
        expert_data.setdefault("description", "Works on various technical tasks")
        expert_data.setdefault("sample_tasks", [])
        
        return expert_data
        
    except Exception as e:
        print(f"Error generating expert {expert_num}: {e}")
        # Return a fallback expert
        return {
            "name": f"Expert {expert_num:02d}",
            "type": "Writer" if expert_num % 2 == 0 else "Reviewer",
            "aht": 4.0,
            "languages": ["Python", "JavaScript"],
            "claimed_count": 5,
            "completed_count": 5,
            "signed_off_count": 5,
            "description": "Works on various technical tasks",
            "sample_tasks": []
        }


def add_expert_from_dict(expert: Dict[str, Any], experts: List[Dict[str, Any]]) -> bool:
    """Add an expert to the list, checking for duplicates."""
    # Check if expert with same name already exists
    existing_expert = next((e for e in experts if e['name'] == expert['name']), None)
    if existing_expert:
        print(f"Warning: Expert with name '{expert['name']}' already exists. Skipping.")
        return False
    
    experts.append(expert)
    return True


def main():
    parser = argparse.ArgumentParser(description='Add experts to the database')
    parser.add_argument('--file', '-f', type=str, help='JSON file containing expert(s) to add')
    parser.add_argument('--generate', '-g', type=int, help='Generate N experts using Grok')
    parser.add_argument('--name', type=str, help='Expert name (for single expert)')
    parser.add_argument('--type', type=str, choices=['Writer', 'Reviewer'], help='Expert type')
    parser.add_argument('--languages', type=str, nargs='+', help='Programming languages')
    parser.add_argument('--aht', type=float, help='Average Handle Time in minutes')
    
    args = parser.parse_args()
    
    # Load existing experts
    experts = load_existing_experts()
    print(f"Loaded {len(experts)} existing experts from database")
    
    new_experts = []
    
    # Option 1: Generate experts using Grok
    if args.generate:
        if not GROK_AVAILABLE:
            print("Error: xai-sdk not installed. Cannot generate experts with Grok.")
            sys.exit(1)
        
        api_key = os.getenv("XAI_API_KEY") or os.getenv("GROK_API_KEY")
        if not api_key:
            print("Error: XAI_API_KEY or GROK_API_KEY environment variable not set")
            sys.exit(1)
        
        grok_client = Client(api_key=api_key)
        print(f"\nGenerating {args.generate} experts using Grok...")
        
        for i in range(args.generate):
            print(f"Generating Expert {i+1}/{args.generate}...", end=" ", flush=True)
            expert = generate_expert_with_grok(grok_client, len(experts) + i)
            if add_expert_from_dict(expert, experts):
                new_experts.append(expert)
                print("✓")
            else:
                print("✗ (duplicate)")
            import time
            time.sleep(1)  # Rate limiting
    
    # Option 2: Load from JSON file
    elif args.file:
        if not os.path.exists(args.file):
            print(f"Error: File '{args.file}' not found")
            sys.exit(1)
        
        with open(args.file, 'r') as f:
            file_data = json.load(f)
        
        # Handle both single expert object and list of experts
        if isinstance(file_data, dict):
            file_data = [file_data]
        
        print(f"\nAdding {len(file_data)} expert(s) from file...")
        for expert in file_data:
            if add_expert_from_dict(expert, experts):
                new_experts.append(expert)
                print(f"✓ Added {expert['name']}")
            else:
                print(f"✗ Skipped {expert['name']} (duplicate)")
    
    # Option 3: Create single expert from command line
    elif args.name and args.type and args.languages and args.aht:
        expert = {
            'name': args.name,
            'type': args.type,
            'languages': args.languages,
            'aht': args.aht,
            'claimed_count': 0,
            'completed_count': 0,
            'signed_off_count': 0,
            'description': '',
            'sample_tasks': []
        }
        if add_expert_from_dict(expert, experts):
            new_experts.append(expert)
            print(f"✓ Added {expert['name']}")
    
    else:
        parser.print_help()
        print("\nExamples:")
        print("  # Generate 5 experts using Grok:")
        print("  python add_experts.py --generate 5")
        print("\n  # Add experts from JSON file:")
        print("  python add_experts.py --file experts.json")
        print("\n  # Add single expert:")
        print("  python add_experts.py --name 'John Doe' --type Writer --languages Python JavaScript --aht 4.0")
        sys.exit(1)
    
    # Save all experts
    if new_experts:
        save_experts(experts)
        print(f"\n✓ Successfully added {len(new_experts)} expert(s)")
        print(f"✓ Total experts in database: {len(experts)}")
        
        # Print summary
        writers = [e for e in experts if e['type'] == 'Writer']
        reviewers = [e for e in experts if e['type'] == 'Reviewer']
        print(f"\nSummary:")
        print(f"  Writers: {len(writers)}")
        print(f"  Reviewers: {len(reviewers)}")
    else:
        print("\nNo new experts added.")


if __name__ == "__main__":
    main()
