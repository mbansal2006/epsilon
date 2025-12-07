#!/usr/bin/env python3
"""
Simple script to start employee activity tracking.
No .env file needed - just run this script.
"""

import os
import sys
import subprocess

def main():
    print("="*60)
    print("Employee Activity Tracker")
    print("="*60)
    print()
    
    # Get Grok API key
    grok_key = os.getenv("GROK_API_KEY")
    if not grok_key:
        print("Grok API key not found in environment.")
        grok_key = input("Enter your Grok API key: ").strip()
        if not grok_key:
            print("Error: API key required")
            sys.exit(1)
        os.environ["GROK_API_KEY"] = grok_key
    
    # Get User ID
    user_id = os.getenv("USER_ID")
    if not user_id:
        user_id = input(f"Enter User ID (or press Enter for '{os.getenv('USER', 'unknown')}'): ").strip()
        if not user_id:
            user_id = os.getenv("USER", "unknown_user")
        os.environ["USER_ID"] = user_id
    
    print()
    print(f"User ID: {user_id}")
    print(f"API Key: {grok_key[:10]}...")
    print()
    
    # Choose action
    print("What would you like to do?")
    print("1. Record a new session (start tracking)")
    print("2. Process existing sessions (generate task descriptions)")
    print("3. View results")
    print()
    choice = input("Enter choice [1-3]: ").strip()
    
    if choice == "1":
        print()
        print("Starting recording...")
        print("Press Ctrl+C to stop when done")
        print()
        try:
            subprocess.run([sys.executable, "record.py"], env=os.environ)
        except KeyboardInterrupt:
            print("\nRecording stopped.")
    
    elif choice == "2":
        print()
        print("Processing sessions...")
        print("This may take a while depending on number of frames...")
        print()
        subprocess.run([
            sys.executable, "process_sessions.py",
            "--data_dir", "data",
            "--output_dir", "output",
            "--grok_api_key", grok_key
        ], env=os.environ)
    
    elif choice == "3":
        print()
        output_file = "output/user_tasks.json"
        if not os.path.exists(output_file):
            print(f"Error: {output_file} not found")
            print("Run option 2 first to process sessions")
            sys.exit(1)
        
        print("Viewing results...")
        print()
        
        # Show summary
        subprocess.run([
            sys.executable, "analyze_user_tasks.py",
            "--user_tasks_file", output_file
        ])
        
        # Ask if they want to see specific user
        print()
        show_user = input(f"View details for user '{user_id}'? [y/N]: ").strip().lower()
        if show_user == 'y':
            subprocess.run([
                sys.executable, "analyze_user_tasks.py",
                "--user_tasks_file", output_file,
                "--user_id", user_id
            ])
    
    else:
        print("Invalid choice")
        sys.exit(1)
    
    print()
    print("Done!")

if __name__ == "__main__":
    main()
