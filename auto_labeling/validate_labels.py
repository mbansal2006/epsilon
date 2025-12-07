"""
Validation and Quality Control for Labeled Data

Validates JSON schema, checks bounding boxes, and generates quality reports.
"""

import os
import json
import argparse
from pathlib import Path
from collections import defaultdict
from PIL import Image
import jsonschema

from prompts import SEMANTIC_ACTION_SCHEMA


def load_labeled_data(input_file: str) -> list:
    """Load labeled data from JSONL file."""
    data = []
    with open(input_file, "r") as f:
        for line in f:
            if line.strip():
                data.append(json.loads(line))
    return data


def validate_json_schema(semantic_action: dict) -> tuple[bool, str]:
    """Validate semantic action against JSON schema."""
    try:
        jsonschema.validate(instance=semantic_action, schema=SEMANTIC_ACTION_SCHEMA)
        return True, ""
    except jsonschema.ValidationError as e:
        return False, str(e)


def validate_bounding_box(bbox: list, image_path: str) -> tuple[bool, str]:
    """Validate bounding box is within image bounds."""
    if not os.path.exists(image_path):
        return False, "Image file not found"
    
    try:
        img = Image.open(image_path)
        width, height = img.size
        
        if len(bbox) != 4:
            return False, f"Bounding box must have 4 values, got {len(bbox)}"
        
        x_min, y_min, x_max, y_max = bbox
        
        if x_min < 0 or y_min < 0 or x_max > width or y_max > height:
            return False, f"Bounding box [{x_min}, {y_min}, {x_max}, {y_max}] out of image bounds [{width}, {height}]"
        
        if x_min >= x_max or y_min >= y_max:
            return False, f"Invalid bounding box: min >= max"
        
        return True, ""
    except Exception as e:
        return False, f"Error validating bbox: {e}"


def validate_labeled_data(data: list) -> dict:
    """Validate all labeled data and generate statistics."""
    stats = {
        "total": len(data),
        "valid_json": 0,
        "invalid_json": 0,
        "valid_bbox": 0,
        "invalid_bbox": 0,
        "high_confidence": 0,  # confidence > 0.7
        "low_confidence": 0,   # confidence <= 0.7
        "element_types": defaultdict(int),
        "roles": defaultdict(int),
        "errors": []
    }
    
    for i, item in enumerate(data):
        semantic_action = item.get("semantic_action", {})
        
        # Validate JSON schema
        valid_json, json_error = validate_json_schema(semantic_action)
        if valid_json:
            stats["valid_json"] += 1
        else:
            stats["invalid_json"] += 1
            stats["errors"].append({
                "index": i,
                "frame_path": item.get("frame_path"),
                "error": f"JSON schema: {json_error}"
            })
            continue  # Skip further validation if JSON invalid
        
        # Validate bounding box
        bbox = semantic_action.get("bounding_box")
        if bbox:
            frame_path = item.get("frame_path")
            valid_bbox, bbox_error = validate_bounding_box(bbox, frame_path)
            if valid_bbox:
                stats["valid_bbox"] += 1
            else:
                stats["invalid_bbox"] += 1
                stats["errors"].append({
                    "index": i,
                    "frame_path": frame_path,
                    "error": f"Bounding box: {bbox_error}"
                })
        
        # Check confidence
        confidence = semantic_action.get("confidence", 0.0)
        if confidence > 0.7:
            stats["high_confidence"] += 1
        else:
            stats["low_confidence"] += 1
        
        # Count element types and roles
        element_type = semantic_action.get("element_type", "unknown")
        role = semantic_action.get("role", "unknown")
        stats["element_types"][element_type] += 1
        stats["roles"][role] += 1
    
    return stats


def generate_report(stats: dict, output_file: str):
    """Generate quality report."""
    report = {
        "summary": {
            "total_samples": stats["total"],
            "valid_json_rate": stats["valid_json"] / stats["total"] if stats["total"] > 0 else 0,
            "valid_bbox_rate": stats["valid_bbox"] / stats["total"] if stats["total"] > 0 else 0,
            "high_confidence_rate": stats["high_confidence"] / stats["total"] if stats["total"] > 0 else 0,
        },
        "validation": {
            "valid_json": stats["valid_json"],
            "invalid_json": stats["invalid_json"],
            "valid_bbox": stats["valid_bbox"],
            "invalid_bbox": stats["invalid_bbox"],
        },
        "confidence": {
            "high_confidence": stats["high_confidence"],
            "low_confidence": stats["low_confidence"],
        },
        "element_types": dict(stats["element_types"]),
        "roles": dict(stats["roles"]),
        "errors": stats["errors"][:100]  # Limit to first 100 errors
    }
    
    # Save report
    with open(output_file, "w") as f:
        json.dump(report, f, indent=2)
    
    # Print summary
    print("\n" + "="*60)
    print("LABELING QUALITY REPORT")
    print("="*60)
    print(f"Total samples: {stats['total']}")
    print(f"Valid JSON: {stats['valid_json']} ({stats['valid_json']/stats['total']*100:.1f}%)")
    print(f"Valid bounding boxes: {stats['valid_bbox']} ({stats['valid_bbox']/stats['total']*100:.1f}%)")
    print(f"High confidence (>0.7): {stats['high_confidence']} ({stats['high_confidence']/stats['total']*100:.1f}%)")
    print(f"\nElement types: {dict(stats['element_types'])}")
    print(f"\nRoles: {dict(stats['roles'])}")
    print(f"\nErrors: {len(stats['errors'])}")
    if stats['errors']:
        print("First 5 errors:")
        for error in stats['errors'][:5]:
            print(f"  {error['frame_path']}: {error['error']}")
    print("="*60)
    print(f"\nFull report saved to: {output_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate labeled data")
    parser.add_argument("--input_file", required=True, help="Input JSONL file with labeled data")
    parser.add_argument("--output_report", required=True, help="Output JSON report file")
    
    args = parser.parse_args()
    
    print(f"Loading labeled data from {args.input_file}...")
    data = load_labeled_data(args.input_file)
    print(f"Loaded {len(data)} labeled samples")
    
    print("Validating...")
    stats = validate_labeled_data(data)
    
    generate_report(stats, args.output_report)
