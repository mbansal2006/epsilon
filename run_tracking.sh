#!/bin/bash
# Simple script to run employee activity tracking

set -e

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}Employee Activity Tracking Setup${NC}"
echo "=================================="
echo ""

# Check for Grok API key
if [ -z "$GROK_API_KEY" ]; then
    echo -e "${YELLOW}Warning: GROK_API_KEY not set${NC}"
    echo "Please set it with: export GROK_API_KEY='your-key'"
    echo ""
    read -p "Enter Grok API key (or press Enter to skip): " api_key
    if [ ! -z "$api_key" ]; then
        export GROK_API_KEY="$api_key"
    else
        echo -e "${RED}Error: GROK_API_KEY is required${NC}"
        exit 1
    fi
fi

# Check for User ID
if [ -z "$USER_ID" ]; then
    echo -e "${YELLOW}USER_ID not set, using system username${NC}"
    export USER_ID="${USER:-unknown_user}"
fi

echo -e "${GREEN}Configuration:${NC}"
echo "  User ID: $USER_ID"
echo "  API Key: ${GROK_API_KEY:0:10}..."
echo ""

# Check if data directory exists
if [ ! -d "data" ]; then
    echo "Creating data directory..."
    mkdir -p data
fi

# Check if output directory exists
if [ ! -d "output" ]; then
    echo "Creating output directory..."
    mkdir -p output
fi

echo ""
echo "Choose an option:"
echo "1) Record a new session (start tracking)"
echo "2) Process existing sessions (generate task descriptions)"
echo "3) View results (analyze user tasks)"
echo "4) Full workflow (record → process → view)"
echo ""
read -p "Enter choice [1-4]: " choice

case $choice in
    1)
        echo -e "${GREEN}Starting recording...${NC}"
        echo "Press Ctrl+C to stop"
        python record.py
        ;;
    2)
        echo -e "${GREEN}Processing sessions...${NC}"
        python process_sessions.py \
            --data_dir data \
            --output_dir output \
            --grok_api_key "$GROK_API_KEY"
        ;;
    3)
        echo -e "${GREEN}Viewing results...${NC}"
        if [ -f "output/user_tasks.json" ]; then
            python analyze_user_tasks.py --user_tasks_file output/user_tasks.json
        else
            echo -e "${RED}Error: output/user_tasks.json not found${NC}"
            echo "Run option 2 first to process sessions"
        fi
        ;;
    4)
        echo -e "${GREEN}Recording session...${NC}"
        echo "Press Ctrl+C when done working"
        python record.py
        echo ""
        echo -e "${GREEN}Processing session...${NC}"
        python process_sessions.py \
            --data_dir data \
            --output_dir output \
            --grok_api_key "$GROK_API_KEY"
        echo ""
        echo -e "${GREEN}Viewing results...${NC}"
        if [ -f "output/user_tasks.json" ]; then
            python analyze_user_tasks.py \
                --user_tasks_file output/user_tasks.json \
                --user_id "$USER_ID"
        fi
        ;;
    *)
        echo -e "${RED}Invalid choice${NC}"
        exit 1
        ;;
esac

echo ""
echo -e "${GREEN}Done!${NC}"
