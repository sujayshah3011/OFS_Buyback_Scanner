# Monthly OFS & Buyback Radar Setup

This system lets you **run once per month** to fetch all OFS and Buyback opportunities for the entire month, storing them persistently in your dashboard.

## 🎯 How It Works

1. **Monthly Data Fetcher** - Runs once per month to grab all opportunities
2. **Persistent Storage** - Saves data locally so you don't need to re-fetch
3. **Smart Dashboard** - Shows active vs expired opportunities with filtering
4. **Auto-Updates** - Optional cron setup for hands-off operation

## 📁 Files Overview

### Core Files
- `monthly_fetcher.py` - Main script to fetch monthly data
- `ofs-buyback-radar.html` - Interactive dashboard
- `ofs_buyback_scanner.py` - Original scanner (dependency)
- `requirements.txt` - Python dependencies

### Generated Files (Auto-created)
- `monthly_data_YYYY_MM.json` - Raw data for each month
- `monthly_dashboard_data.js` - Dashboard loader script

### Utility Scripts
- `update_monthly.sh` - Simple update script
- `setup_cron.sh` - Auto-setup monthly cron job

## 🚀 Quick Start

### 1. Initial Setup
```bash
# Install dependencies (one-time)
pip3 install -r requirements.txt

# Fetch current month's data
python3 monthly_fetcher.py
```

### 2. View Dashboard
```bash
# Start local server (if not running)
python3 -m http.server 8000

# Visit dashboard
open http://localhost:8000/ofs-buyback-radar.html
```

### 3. Monthly Updates
```bash
# Manual update (run on 1st of each month)
./update_monthly.sh

# OR setup automatic updates
./setup_cron.sh
```

## 📊 Dashboard Features

### Smart Filtering
- **"Hide Expired"** - Show only active opportunities
- **"Show Expired"** - Include historical data
- **Active Count** - "(X tracked, Y active)" counters

### Visual Indicators
- 🟢 **Active** - Green badges for current opportunities
- ⚪ **Expired** - Grayed out with "Expired" badge
- 📅 **Dates** - Full date ranges shown

### Interactive Elements
- **Add/Edit** - Manual entry for unlisted opportunities
- **Sliders** - Adjust oversubscription assumptions (OFS)
- **Calculations** - Real-time premium and cutoff estimates

## 🗓️ Monthly Workflow

### Recommended Schedule
- **1st of month**: Run `./update_monthly.sh`
- **Weekly**: Check dashboard for any new manual entries needed
- **As needed**: Add manual opportunities not in Zerodha bulletin

### Data Sources
- **Primary**: Zerodha monthly bulletin (auto-fetched)
- **Secondary**: Manual entry from NSE/BSE circulars
- **Prices**: Yahoo Finance (auto-updated)

## ⚙️ Advanced Setup

### Automatic Updates (Cron)
```bash
# Setup monthly auto-update (1st of month, 9 AM)
./setup_cron.sh

# Manual cron entry:
0 9 1 * * cd /path/to/files && ./update_monthly.sh >> monthly_update.log 2>&1
```

### Custom Data Sources
Modify `monthly_fetcher.py` to:
- Fetch from different months
- Add custom data sources
- Change date parsing logic
- Adjust filtering criteria

### Dashboard Customization
Edit `ofs-buyback-radar.html` to:
- Change visual styling
- Add custom calculations
- Modify filtering logic
- Add new data fields

## 🔍 Data Structure

### Monthly Data File
```json
{
  "generated_at": "2026-07-17T11:09:42.729168",
  "month": "July 2026",
  "source_urls": {
    "buyback": "https://zerodha.com/...",
    "ofs": "https://zerodha.com/..."
  },
  "ofs_entries": [...],
  "buyback_entries": [...],
  "summary": {
    "total_ofs": 3,
    "total_buybacks": 5,
    "active_ofs": 0,
    "active_buybacks": 0
  }
}
```

### Entry Format
```json
{
  "id": "monthly_ofs_0_1784266782",
  "company": "COMPANY_NAME",
  "floor": 1400.0,
  "cmp": 1400.0,
  "date": "July 7 10:00 AM → July 7, 03:30 PM",
  "startDateParsed": "2026-07-07T00:00:00",
  "endDateParsed": "2026-07-07T00:00:00",
  "isActive": false,
  "source_url": "https://..."
}
```

## 🐛 Troubleshooting

### No Data Found
- Check internet connection
- Verify Zerodha bulletin URLs are accessible
- Run with debug: `python3 monthly_fetcher.py --debug`

### Dashboard Not Loading
- Ensure `monthly_dashboard_data.js` exists
- Check browser console for errors
- Verify local server is running

### Dates Not Parsing
- Check date formats in source data
- Modify `parse_date_range()` function
- Add new date patterns as needed

### Missing Opportunities
- Some opportunities might not be in Zerodha bulletin
- Add manually through dashboard "+" button
- Check NSE/BSE directly for unlisted entries

## 📈 Future Enhancements

### Planned Features
- **Multi-month view** - Compare across months
- **Email alerts** - Notify for new opportunities
- **Portfolio integration** - Track your holdings
- **Advanced filtering** - By sector, premium range, etc.

### API Integration Ideas
- Direct NSE/BSE API access (if available)
- Broker API integration
- Real-time price feeds
- Automated bidding alerts

## 📞 Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the original scanner README.md
3. Debug with verbose logging: `--debug` flag
4. Examine the generated JSON data files

## 📜 License

Same as the original OFS Buyback Scanner - use at your own risk for educational/personal purposes.