"""
Generate 30 expert profiles using Grok 4.1 API.
Each expert profile includes workflow data from vision pipeline integration.
"""

import os
import json
import time
from typing import Dict, Any, List
from pathlib import Path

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
except ImportError:
    print("Error: xai-sdk not installed. Install with: pip install xai-sdk")
    exit(1)


def generate_expert_profile(grok_client: Client, expert_num: int) -> Dict[str, Any]:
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


def main():
    """Generate 30 expert profiles."""
    api_key = os.getenv("XAI_API_KEY") or os.getenv("GROK_API_KEY")
    if not api_key:
        print("Error: XAI_API_KEY or GROK_API_KEY environment variable not set")
        exit(1)
    
    grok_client = Client(api_key=api_key)
    
    print("Generating 30 expert profiles using Grok 4.1...")
    print("=" * 60)
    
    experts = []
    output_path = Path(__file__).parent / "data" / "sample_pipeline.json"
    
    for i in range(30):
        print(f"Generating Expert {i:02d}...", end=" ", flush=True)
        expert = generate_expert_profile(grok_client, i)
        experts.append(expert)
        print("✓")
        
        # Rate limiting - be nice to the API
        time.sleep(1)
    
    # Save to file
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as f:
        json.dump(experts, f, indent=2)
    
    print("=" * 60)
    print(f"✓ Generated {len(experts)} expert profiles")
    print(f"✓ Saved to {output_path}")
    
    # Print summary
    writers = [e for e in experts if e['type'] == 'Writer']
    reviewers = [e for e in experts if e['type'] == 'Reviewer']
    
    print(f"\nSummary:")
    print(f"  Writers: {len(writers)}")
    print(f"  Reviewers: {len(reviewers)}")
    print(f"  Average AHT: {sum(e['aht'] for e in experts) / len(experts):.2f} minutes")
    
    # Count languages
    all_languages = {}
    for expert in experts:
        for lang in expert['languages']:
            all_languages[lang] = all_languages.get(lang, 0) + 1
    
    print(f"\nTop Languages:")
    for lang, count in sorted(all_languages.items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"  {lang}: {count} experts")


if __name__ == "__main__":
    main()
