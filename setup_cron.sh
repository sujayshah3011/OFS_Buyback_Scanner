#!/bin/bash

echo "⏰ Setting up monthly auto-update"
echo "================================"
echo ""

# Get the current directory
CURRENT_DIR=$(pwd)

echo "📍 Current directory: $CURRENT_DIR"
echo ""

# Create the cron job entry
CRON_ENTRY="0 9 1 * * cd $CURRENT_DIR && ./update_monthly.sh >> monthly_update.log 2>&1"

echo "📋 Proposed cron job (runs 1st of each month at 9 AM):"
echo "   $CRON_ENTRY"
echo ""

read -p "❓ Add this to your crontab? (y/n): " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    # Add to crontab
    (crontab -l 2>/dev/null; echo "$CRON_ENTRY") | crontab -
    echo "✅ Cron job added successfully!"
    echo ""
    echo "📅 The script will now run automatically on the 1st of each month"
    echo "📄 Check logs in: $CURRENT_DIR/monthly_update.log"
else
    echo "⏭️  Skipped cron setup. You can run manually with: ./update_monthly.sh"
fi

echo ""
echo "🔍 Current crontab entries:"
crontab -l