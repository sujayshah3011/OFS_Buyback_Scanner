#!/bin/bash

echo "📅 Monthly OFS & Buyback Update"
echo "=============================="
echo ""

# Run the monthly fetcher
echo "🔄 Fetching latest monthly data..."
python3 monthly_fetcher.py

echo ""
echo "✅ Monthly update complete!"
echo ""
echo "🌐 Your dashboard is ready at: http://localhost:8000/ofs-buyback-radar.html"
echo ""
echo "💡 Set a monthly reminder to run this script on the 1st of each month:"
echo "   ./update_monthly.sh"
echo ""