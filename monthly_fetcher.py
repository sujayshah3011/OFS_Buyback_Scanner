#!/usr/bin/env python3
"""
Monthly OFS & Buyback Data Fetcher
Run once per month to fetch and store all opportunities for the entire month.
Creates a persistent data file that the dashboard can use without needing to re-fetch.
"""

import sys
import os
import json
from datetime import datetime, timedelta
import re

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ofs_buyback_scanner

def parse_date_range(date_str):
    """Parse various date formats and return start/end dates"""
    if not date_str:
        return None, None
    
    try:
        # Handle DD-MM-YYYY format (buyback dates)
        if re.match(r'\d{2}-\d{2}-\d{4}', date_str):
            date_obj = datetime.strptime(date_str, '%d-%m-%Y')
            return date_obj, date_obj
        
        # Handle "Month DD" format (OFS dates)  
        if 'July' in date_str or 'August' in date_str or 'September' in date_str:
            month_map = {'January': 1, 'February': 2, 'March': 3, 'April': 4, 'May': 5, 'June': 6,
                        'July': 7, 'August': 8, 'September': 9, 'October': 10, 'November': 11, 'December': 12}
            
            for month_name, month_num in month_map.items():
                if month_name in date_str:
                    day_match = re.search(r'(\d+)', date_str)
                    if day_match:
                        day = int(day_match.group(1))
                        year = datetime.now().year  # Current year
                        date_obj = datetime(year, month_num, day)
                        return date_obj, date_obj
        
        return None, None
    except Exception:
        return None, None

def is_future_opportunity(start_date, end_date):
    """Check if an opportunity is in the future or currently active"""
    if not end_date:
        return True  # If no end date, assume it might be future
    
    today = datetime.now()
    return end_date.date() >= today.date()

def fetch_monthly_data():
    """Fetch all OFS and Buyback data for the current month"""
    print(f"🗓️  Fetching monthly data for {datetime.now().strftime('%B %Y')}...")
    
    try:
        # Fetch data using the scanner
        buyback_url, ofs_url = ofs_buyback_scanner.fetch_bulletin_urls(debug=False)
        
        print(f"📋 Found bulletin URLs:")
        print(f"   Buybacks: {buyback_url}")
        print(f"   OFS: {ofs_url}")
        
        buyback_rows_raw = ofs_buyback_scanner.fetch_table(buyback_url, debug=False) if buyback_url else []
        ofs_rows_raw = ofs_buyback_scanner.fetch_table(ofs_url, debug=False) if ofs_url else []
        
        print(f"📊 Raw data fetched: {len(ofs_rows_raw)} OFS, {len(buyback_rows_raw)} Buybacks")
        
        # Process the data
        ofs_rows, bb_rows = ofs_buyback_scanner.build_entries(buyback_rows_raw, ofs_rows_raw, debug=False)
        
        print(f"🔄 Processed data: {len(ofs_rows)} OFS, {len(bb_rows)} Buybacks")
        
        return ofs_rows, bb_rows, buyback_url, ofs_url
        
    except Exception as e:
        print(f"❌ Error fetching data: {e}")
        return [], [], None, None

def convert_to_monthly_format(ofs_rows, bb_rows, bb_url, ofs_url):
    """Convert scanner data to monthly dashboard format with date parsing"""
    
    monthly_data = {
        'generated_at': datetime.now().isoformat(),
        'month': datetime.now().strftime('%B %Y'),
        'source_urls': {
            'buyback': bb_url,
            'ofs': ofs_url
        },
        'ofs_entries': [],
        'buyback_entries': [],
        'summary': {
            'total_ofs': len(ofs_rows),
            'total_buybacks': len(bb_rows),
            'active_ofs': 0,
            'active_buybacks': 0
        }
    }
    
    # Process OFS entries
    for i, ofs in enumerate(ofs_rows):
        company = ofs.get('company', '').replace('(NSE)', '').replace('(BSE)', '').strip()
        floor_price = ofs.get('floor', 0) or 0
        cmp = ofs.get('cmp', 0) or floor_price
        
        start_date_str = ofs.get('start', '')
        end_date_str = ofs.get('end', '')
        
        # Parse dates
        start_date, _ = parse_date_range(start_date_str)
        _, end_date = parse_date_range(end_date_str)
        
        is_active = is_future_opportunity(start_date, end_date)
        if is_active:
            monthly_data['summary']['active_ofs'] += 1
        
        if company:
            entry = {
                'id': f'monthly_ofs_{i}_{int(datetime.now().timestamp())}',
                'company': company,
                'floor': float(floor_price) if floor_price else 0,
                'cmp': float(cmp) if cmp else float(floor_price) if floor_price else 0,
                'discount': 0,
                'quota': 20,
                'date': f"{start_date_str} → {end_date_str}",
                'startDate': start_date_str,
                'endDate': end_date_str,
                'startDateParsed': start_date.isoformat() if start_date else None,
                'endDateParsed': end_date.isoformat() if end_date else None,
                'symbol': company,
                'subMultiple': 2,
                'isActive': is_active,
                'source_url': ofs.get('source_url', ''),
                'cutoff_published': ofs.get('cutoff_published', None)
            }
            monthly_data['ofs_entries'].append(entry)
    
    # Process Buyback entries
    for i, bb in enumerate(bb_rows):
        company = bb.get('company', '')
        price = bb.get('price', 0) or 0
        cmp = bb.get('cmp', 0) or price
        
        start_date_str = bb.get('start', '')
        end_date_str = bb.get('end', '')
        
        # Parse dates
        start_date, _ = parse_date_range(start_date_str)
        _, end_date = parse_date_range(end_date_str)
        
        is_active = is_future_opportunity(start_date, end_date)
        if is_active:
            monthly_data['summary']['active_buybacks'] += 1
        
        if company:
            entry = {
                'id': f'monthly_bb_{i}_{int(datetime.now().timestamp())}',
                'company': company,
                'price': float(price) if price else 0,
                'cmp': float(cmp) if cmp else 0,
                'method': 'Tender Offer',
                'recordDate': '',
                'dateRange': f"{start_date_str} → {end_date_str}",
                'startDate': start_date_str,
                'endDate': end_date_str,
                'startDateParsed': start_date.isoformat() if start_date else None,
                'endDateParsed': end_date.isoformat() if end_date else None,
                'ratioX': None,
                'ratioY': None,
                'holding': 0,
                'isActive': is_active,
                'premium_pct': bb.get('premium_pct', 0),
                'source_url': bb.get('source_url', ''),
                'settlement': bb.get('settlement', '')
            }
            monthly_data['buyback_entries'].append(entry)
    
    return monthly_data

def save_monthly_data(monthly_data):
    """Save monthly data to a JSON file"""
    filename = f"monthly_data_{datetime.now().strftime('%Y_%m')}.json"
    
    with open(filename, 'w') as f:
        json.dump(monthly_data, f, indent=2, default=str)
    
    print(f"💾 Saved monthly data to {filename}")
    return filename

def generate_monthly_dashboard_script(monthly_data):
    """Generate JavaScript that loads the monthly data into the dashboard"""
    
    script = f"""
// Monthly OFS & Buyback Data - Generated on {monthly_data['generated_at']}
// Source: {monthly_data['month']} bulletin from Zerodha

(function() {{
    console.log('Loading monthly data for {monthly_data["month"]}...');
    
    const monthlyData = {json.dumps(monthly_data, indent=2, default=str)};
    
    // Wait for page load
    if (document.readyState === 'loading') {{
        document.addEventListener('DOMContentLoaded', loadMonthlyData);
    }} else {{
        loadMonthlyData();
    }}
    
    function loadMonthlyData() {{
        try {{
            // Clear any existing auto entries from daily runs
            const existingOfs = JSON.parse(localStorage.getItem('ofs-entries') || '[]');
            const existingBb = JSON.parse(localStorage.getItem('buyback-entries') || '[]');
            
            // Remove old auto entries (both daily and monthly)
            const filteredOfs = existingOfs.filter(e => 
                !e.id.startsWith('ofs_auto_') && !e.id.startsWith('monthly_ofs_'));
            const filteredBb = existingBb.filter(e => 
                !e.id.startsWith('bb_auto_') && !e.id.startsWith('monthly_bb_'));
            
            // Add monthly data
            const mergedOfs = [...filteredOfs, ...monthlyData.ofs_entries];
            const mergedBb = [...filteredBb, ...monthlyData.buyback_entries];
            
            // Save to localStorage
            localStorage.setItem('ofs-entries', JSON.stringify(mergedOfs));
            localStorage.setItem('buyback-entries', JSON.stringify(mergedBb));
            localStorage.setItem('monthly-data-info', JSON.stringify({{
                generated_at: monthlyData.generated_at,
                month: monthlyData.month,
                summary: monthlyData.summary
            }}));
            
            // Update dashboard if functions are available
            if (typeof loadAll === 'function') {{
                loadAll();
            }}
            
            console.log(`📊 Loaded monthly data: ${{monthlyData.summary.active_ofs}} active OFS, ${{monthlyData.summary.active_buybacks}} active Buybacks`);
            console.log(`📅 Total entries: ${{monthlyData.ofs_entries.length}} OFS, ${{monthlyData.buyback_entries.length}} Buybacks`);
            
            // Show info banner if element exists
            const infoBanner = document.getElementById('monthly-info-banner');
            if (infoBanner) {{
                infoBanner.innerHTML = `
                    <div class="notice-box">
                        <div><b>Monthly Data:</b> Loaded {monthly_data["month"]} bulletin with ${{monthlyData.summary.active_ofs}} active OFS and ${{monthlyData.summary.active_buybacks}} active Buybacks (Total: ${{monthlyData.ofs_entries.length + monthlyData.buyback_entries.length}} entries)</div>
                    </div>
                `;
                infoBanner.style.display = 'block';
            }}
            
        }} catch(e) {{
            console.error('Failed to load monthly data:', e);
        }}
    }}
}})();
"""
    return script

def main():
    print("🚀 Monthly OFS & Buyback Fetcher")
    print("=" * 50)
    
    # Fetch all data for the month
    ofs_rows, bb_rows, bb_url, ofs_url = fetch_monthly_data()
    
    if not ofs_rows and not bb_rows:
        print("❌ No data found. Check your connection and try again.")
        return
    
    # Convert to monthly format
    monthly_data = convert_to_monthly_format(ofs_rows, bb_rows, bb_url, ofs_url)
    
    # Save the data
    filename = save_monthly_data(monthly_data)
    
    # Generate dashboard script
    script = generate_monthly_dashboard_script(monthly_data)
    
    script_filename = 'monthly_dashboard_data.js'
    with open(script_filename, 'w') as f:
        f.write(script)
    
    # Summary
    print("\n📊 MONTHLY SUMMARY")
    print("=" * 30)
    print(f"Month: {monthly_data['month']}")
    print(f"Generated: {monthly_data['generated_at']}")
    print(f"Total OFS: {monthly_data['summary']['total_ofs']} ({monthly_data['summary']['active_ofs']} active)")
    print(f"Total Buybacks: {monthly_data['summary']['total_buybacks']} ({monthly_data['summary']['active_buybacks']} active)")
    print(f"Data file: {filename}")
    print(f"Dashboard script: {script_filename}")
    
    print(f"\n✅ SETUP COMPLETE!")
    print(f"📁 Files created:")
    print(f"   • {filename} (raw data)")
    print(f"   • {script_filename} (dashboard loader)")
    print(f"\n🌐 Next steps:")
    print(f"   1. Update your dashboard HTML to include: <script src='{script_filename}'></script>")
    print(f"   2. Visit: http://localhost:8000/ofs-buyback-radar.html")
    print(f"   3. Re-run this script next month for fresh data")
    
    # Show active opportunities
    if monthly_data['summary']['active_ofs'] > 0 or monthly_data['summary']['active_buybacks'] > 0:
        print(f"\n🎯 ACTIVE OPPORTUNITIES:")
        
        for ofs in monthly_data['ofs_entries']:
            if ofs['isActive']:
                print(f"   🔹 OFS: {ofs['company']} - Floor ₹{ofs['floor']} ({ofs['date']})")
        
        for bb in monthly_data['buyback_entries']:
            if bb['isActive']:
                premium = f" (+{bb['premium_pct']:.1f}%)" if bb.get('premium_pct') else ""
                print(f"   🔸 Buyback: {bb['company']} - ₹{bb['price']}{premium} ({bb['dateRange']})")
    else:
        print(f"\n⏰ No active opportunities found (all entries appear to be expired)")

if __name__ == "__main__":
    main()