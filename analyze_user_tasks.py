"""
Analyze User Tasks

View and analyze what employees are doing based on their task descriptions.
"""

import json
import argparse
from collections import defaultdict
from datetime import datetime


def load_user_tasks(user_tasks_file: str):
    """Load user tasks from JSON file."""
    with open(user_tasks_file, "r") as f:
        return json.load(f)


def print_user_summary(user_tasks_data: dict):
    """Print summary of all users."""
    print("="*80)
    print("USER ACTIVITY SUMMARY")
    print("="*80)
    print(f"Total users: {user_tasks_data['total_users']}")
    print(f"Total tasks: {user_tasks_data['total_tasks']}")
    print()
    
    # Sort users by number of tasks
    users_sorted = sorted(
        user_tasks_data["users"].items(),
        key=lambda x: x[1]["num_tasks"],
        reverse=True
    )
    
    for user_id, user_data in users_sorted:
        print(f"User: {user_id}")
        print(f"  Tasks: {user_data['num_tasks']}")
        print(f"  Total time: {user_data['total_duration_hours']:.2f} hours")
        print()


def print_user_details(user_tasks_data: dict, user_id: str = None):
    """Print detailed task list for a user."""
    if user_id:
        if user_id not in user_tasks_data["users"]:
            print(f"User '{user_id}' not found")
            return
        
        users_to_show = [(user_id, user_tasks_data["users"][user_id])]
    else:
        users_to_show = user_tasks_data["users"].items()
    
    for uid, user_data in users_to_show:
        print("="*80)
        print(f"USER: {uid}")
        print("="*80)
        print(f"Total tasks: {user_data['num_tasks']}")
        print(f"Total time: {user_data['total_duration_hours']:.2f} hours")
        print()
        
        print("Tasks:")
        print("-"*80)
        for i, task in enumerate(user_data["tasks"], 1):
            duration_min = task["duration"] / 60
            print(f"{i}. {task['task_description']}")
            print(f"   Duration: {duration_min:.1f} minutes")
            print(f"   Actions: {task['num_actions']}")
            if task.get("start_time"):
                start_time = datetime.fromtimestamp(task["start_time"]).strftime("%Y-%m-%d %H:%M:%S")
                print(f"   Started: {start_time}")
            print()


def analyze_task_patterns(user_tasks_data: dict):
    """Analyze common task patterns across all users."""
    print("="*80)
    print("TASK PATTERN ANALYSIS")
    print("="*80)
    
    # Count task descriptions
    task_counts = defaultdict(int)
    task_durations = defaultdict(list)
    
    for user_data in user_tasks_data["users"].values():
        for task in user_data["tasks"]:
            desc = task["task_description"].lower()
            task_counts[desc] += 1
            task_durations[desc].append(task["duration"])
    
    # Sort by frequency
    sorted_tasks = sorted(task_counts.items(), key=lambda x: x[1], reverse=True)
    
    print("Most common tasks:")
    print("-"*80)
    for desc, count in sorted_tasks[:20]:
        avg_duration = sum(task_durations[desc]) / len(task_durations[desc]) / 60
        print(f"{count:3d}x  {desc}")
        print(f"      Avg duration: {avg_duration:.1f} minutes")
        print()


def analyze_time_distribution(user_tasks_data: dict):
    """Analyze time distribution across users."""
    print("="*80)
    print("TIME DISTRIBUTION")
    print("="*80)
    
    user_times = [
        (uid, data["total_duration_hours"])
        for uid, data in user_tasks_data["users"].items()
    ]
    user_times.sort(key=lambda x: x[1], reverse=True)
    
    total_hours = sum(time for _, time in user_times)
    
    print(f"Total time tracked: {total_hours:.2f} hours")
    print()
    print("Time per user:")
    print("-"*80)
    for uid, hours in user_times:
        percentage = (hours / total_hours * 100) if total_hours > 0 else 0
        print(f"{uid:20s}: {hours:6.2f} hours ({percentage:5.1f}%)")
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyze user tasks")
    parser.add_argument("--user_tasks_file", default="output/user_tasks.json", help="User tasks JSON file")
    parser.add_argument("--user_id", default=None, help="Show details for specific user")
    parser.add_argument("--patterns", action="store_true", help="Analyze task patterns")
    parser.add_argument("--time_distribution", action="store_true", help="Show time distribution")
    
    args = parser.parse_args()
    
    print(f"Loading user tasks from {args.user_tasks_file}...")
    user_tasks_data = load_user_tasks(args.user_tasks_file)
    
    if args.user_id:
        print_user_details(user_tasks_data, args.user_id)
    else:
        print_user_summary(user_tasks_data)
    
    if args.patterns:
        analyze_task_patterns(user_tasks_data)
    
    if args.time_distribution:
        analyze_time_distribution(user_tasks_data)
    
    if not args.user_id and not args.patterns and not args.time_distribution:
        print("\nUse --user_id USER_ID to see detailed task list for a user")
        print("Use --patterns to see common task patterns")
        print("Use --time_distribution to see time distribution")
