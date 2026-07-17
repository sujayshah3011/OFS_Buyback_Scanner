# OFS & Buyback Radar 📊

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Platform](https://img.shields.io/badge/platform-linux%20%7C%20macos%20%7C%20windows-lightgrey)
![Market](https://img.shields.io/badge/market-Indian%20Stocks-orange)

> **Monthly automated tracking of Indian stock market Offers for Sale (OFS) and Buyback opportunities with intelligent cutoff price estimation.**

A comprehensive system to monitor OFS and Buyback announcements from Indian stock exchanges with an interactive dashboard for retail investors. Run once monthly to capture all opportunities with smart active/expired filtering.

## ✨ Features

- 🎯 **Interactive Dashboard** - Modern web interface with dark theme
- 📅 **Monthly Data Fetching** - Run once per month, not daily
- 🔄 **Smart Filtering** - Hide/show expired opportunities  
- 💰 **Cutoff Estimation** - OFS retail price predictions with adjustable assumptions
- 📈 **Premium Calculations** - Real-time buyback premium analysis
- 📊 **Active Tracking** - Visual indicators for current vs expired opportunities
- 🌐 **Offline Ready** - Persistent local storage, works without internet
- ⏰ **Auto-scheduling** - Optional cron setup for hands-off operation

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip3 install -r requirements.txt
```

### 2. Fetch Monthly Data
```bash
# Get current month's OFS & Buyback data
python3 monthly_fetcher.py
```

### 3. Launch Dashboard
```bash
# Start local server
python3 -m http.server 8000

# Open dashboard
open http://localhost:8000/ofs-buyback-radar.html
```

### 4. Monthly Updates
```bash
# Manual update (1st of each month)
./update_monthly.sh

# OR setup automatic cron
./setup_cron.sh
```

## 📊 Dashboard Preview

The interactive dashboard provides:

- **OFS Tracking**: Floor prices, estimated cutoffs, retail discounts
- **Buyback Analysis**: Premium calculations, entitlement estimates  
- **Date Management**: Full date ranges with expiry status
- **Live Calculations**: Adjustable oversubscription multipliers
- **Smart Counters**: "X tracked (Y active)" indicators

## 📁 Project Structure

```
├── monthly_fetcher.py           # Main data fetcher (run monthly)
├── ofs-buyback-radar.html       # Interactive dashboard
├── ofs_buyback_scanner.py       # Core scanner engine
├── update_monthly.sh            # Simple update script
├── setup_cron.sh               # Auto-schedule setup
├── requirements.txt             # Python dependencies
└── .env.example                # Email configuration template
```

## 🛠️ Configuration

### Email Notifications (Optional)
```bash
cp .env.example .env
# Edit .env with your SMTP settings for email reports
```

For Gmail users:
1. Enable 2-Step Verification
2. Generate App Password at [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
3. Use App Password as `SMTP_PASS`

### Automatic Scheduling
```bash
# Setup monthly auto-update (1st of month, 9 AM)
./setup_cron.sh
```

## 📈 Data Sources

- **Primary**: Zerodha monthly bulletins (auto-discovered via RSS)
- **Prices**: Yahoo Finance API for current market prices
- **Verification**: Direct links to NSE/BSE circulars for each opportunity

## 🔧 Advanced Usage

### Manual Testing
```bash
# Test data fetching without dashboard
python3 ofs_buyback_scanner.py --debug --dry-run

# View generated report
cat last_report.html
```

### Custom Data Processing
```bash
# Debug data structure
python3 debug_data.py

# Populate dashboard with daily data
python3 populate_dashboard.py
```

## ⚠️ Important Notes

- **Rate Limiting**: Built-in delays prevent exchange server blocking
- **Data Accuracy**: Estimates are modeling assumptions, not exchange data
- **Coverage**: Shows all opportunities in current month's bulletin
- **Verification**: Always verify final details against official circulars

## 📊 What It Tracks

### OFS (Offer for Sale)
- Floor prices and retail discounts
- Estimated cutoff prices with adjustable oversubscription
- Bidding windows and quota allocations
- Premium/discount to current market price

### Buybacks
- Buyback prices and current premiums
- Entitlement calculations (when ratios available)
- Tender offer windows and record dates
- Settlement timelines

## 🐛 Troubleshooting

**No data found?**
- Check internet connection
- Verify Zerodha bulletin URLs are accessible
- Run with `--debug` flag for detailed logs

**Dashboard not loading?**
- Ensure `monthly_dashboard_data.js` exists
- Check browser console for JavaScript errors
- Verify local server is running on port 8000

## 📜 License

MIT License - Use at your own risk for educational/personal purposes. 

**Disclaimer**: This tool provides estimates and automation for publicly available data. Always verify information against official exchange circulars before making investment decisions.

## 🤝 Contributing

Contributions welcome! Please read the code structure and submit pull requests for:
- New data sources
- Enhanced calculations  
- UI improvements
- Bug fixes

---

**⭐ Star this repo if it helps you catch profitable OFS and Buyback opportunities!**
