#!/bin/bash
#
# Haiti Daily News Brief - Setup Script
#
# This script will:
# 1. Create a Python virtual environment
# 2. Install dependencies
# 3. Help you configure API keys
# 4. Set up the daily scheduler
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "========================================"
echo "  Haiti Daily News Brief - Setup"
echo "========================================"
echo ""

# Check for Python 3
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is required but not installed."
    echo "Please install Python 3 and try again."
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "Found Python $PYTHON_VERSION"

# Create virtual environment
echo ""
echo "Step 1: Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "  Virtual environment created."
else
    echo "  Virtual environment already exists."
fi

# Activate and install dependencies
echo ""
echo "Step 2: Installing dependencies..."
source venv/bin/activate
pip install --upgrade pip > /dev/null
pip install -r requirements.txt
echo "  Dependencies installed."

# Create .env file if it doesn't exist
echo ""
echo "Step 3: Configuring API keys..."

if [ ! -f ".env" ]; then
    cat > .env << 'EOF'
# Haiti Daily News Brief - Configuration
# Fill in your credentials below

# Anthropic API Key (required)
# Get yours at: https://console.anthropic.com/
ANTHROPIC_API_KEY=

# Gmail Configuration (required)
# Your Gmail address
GMAIL_ADDRESS=

# Gmail App Password (NOT your regular password!)
# Create one at: https://myaccount.google.com/apppasswords
# Note: You need 2-factor authentication enabled to create an app password
GMAIL_APP_PASSWORD=

# Recipient email (optional - defaults to GMAIL_ADDRESS)
# RECIPIENT_EMAIL=
EOF

    echo ""
    echo "  Created .env file. Please edit it with your credentials:"
    echo ""
    echo "  1. ANTHROPIC_API_KEY - Get from https://console.anthropic.com/"
    echo ""
    echo "  2. GMAIL_ADDRESS - Your Gmail address"
    echo ""
    echo "  3. GMAIL_APP_PASSWORD - Create at https://myaccount.google.com/apppasswords"
    echo "     (Requires 2-factor authentication enabled)"
    echo ""
    echo "  Edit the file with:"
    echo "    nano $SCRIPT_DIR/.env"
    echo ""
else
    echo "  .env file already exists."
fi

# Scheduler setup
echo ""
echo "Step 4: Setting up daily scheduler..."
echo ""
echo "To schedule the brief for 11:00 AM PST daily, run:"
echo ""
echo "  # Copy the plist file"
echo "  cp $SCRIPT_DIR/com.haitinews.brief.plist ~/Library/LaunchAgents/"
echo ""
echo "  # Load the scheduler"
echo "  launchctl load ~/Library/LaunchAgents/com.haitinews.brief.plist"
echo ""
echo "To unload/disable:"
echo "  launchctl unload ~/Library/LaunchAgents/com.haitinews.brief.plist"
echo ""

# Test commands
echo "========================================"
echo "  Setup Complete!"
echo "========================================"
echo ""
echo "After configuring your .env file, you can:"
echo ""
echo "  # Send a test email"
echo "  cd $SCRIPT_DIR && source venv/bin/activate && python main.py --test"
echo ""
echo "  # Run a dry-run (no email sent)"
echo "  cd $SCRIPT_DIR && source venv/bin/activate && python main.py --dry-run"
echo ""
echo "  # Run the full pipeline"
echo "  cd $SCRIPT_DIR && source venv/bin/activate && python main.py"
echo ""
