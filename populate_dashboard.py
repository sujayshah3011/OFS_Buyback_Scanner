#!/usr/bin/env python3
"""
Populates the OFS & Buyback Radar dashboard with live data from the scanner.
Generates a JavaScript file that auto-fills the dashboard when loaded.
"""

import subprocess
import json
import sys
import os
from datetime import datetime

def run_scanner():
    """Run the scanner and capture the data"""
    try:
        # Run the scanner in debug mode to get the data
        result = subprocess.run([
            sys.executable, 'ofs_buyback_scanner.py', '--debug', '--dry-run'
        ], capture_output=True, text=True, cwd=os.path.dirname(os.path.abspath(__file__)))
        
        if result.returncode != 0:
            print(f"Scanner failed: {result.stderr}")
            return None, None, result.stdout
            
        return None, None, result.stdout
        
    except Exception as e:
        print(f"Error running scanner: {e}")
        return None, None, str(e)

def parse_scanner_data():
    """Parse the actual scanner output to extract structured data"""
    try:
        # Import and run the scanner directly to get structured data
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import ofs_buyback_scanner
        
        # Fetch the data
        buyback_url, ofs_url = ofs_buyback_scanner.fetch_bulletin_urls(debug=False)
        
        buyback_rows_raw = ofs_buyback_scanner.fetch_table(buyback_url, debug=False) if buyback_url else []
        ofs_rows_raw = ofs_buyback_scanner.fetch_table(ofs_url, debug=False) if ofs_url else []
        
        ofs_rows, bb_rows = ofs_buyback_scanner.build_entries(buyback_rows_raw, ofs_rows_raw, debug=False)
        
        return ofs_rows, bb_rows
        
    except Exception as e:
        print(f"Error parsing scanner data: {e}")
        return [], []

def convert_to_dashboard_format(ofs_rows, bb_rows):
    """Convert scanner data to dashboard format"""
    
    dashboard_ofs = []
    for i, ofs in enumerate(ofs_rows):
        company = ofs.get('company', '').replace('(NSE)', '').replace('(BSE)', '').strip()
        floor_price = ofs.get('floor', 0) or 0
        cmp = ofs.get('cmp', 0) or floor_price
        
        # Extract and parse dates properly
        start_date = ofs.get('start', '')
        end_date = ofs.get('end', '')
        
        if company:  # Add all entries, even expired ones
            dashboard_ofs.append({
                'id': f'ofs_auto_{i}_{int(datetime.now().timestamp())}',
                'company': company,
                'floor': float(floor_price) if floor_price else 0,
                'cmp': float(cmp) if cmp else float(floor_price) if floor_price else 0,
                'discount': 0,
                'quota': 20,
                'date': f"{start_date} → {end_date}",
                'startDate': start_date,
                'endDate': end_date,
                'symbol': company,
                'subMultiple': 2,
                'isExpired': is_date_expired(end_date)
            })
    
    dashboard_bb = []
    for i, bb in enumerate(bb_rows):
        company = bb.get('company', '')
        price = bb.get('price', 0) or 0
        cmp = bb.get('cmp', 0) or price
        
        # Extract dates
        start_date = bb.get('start', '')
        end_date = bb.get('end', '')
        
        if company:  # Add all entries, even expired ones
            dashboard_bb.append({
                'id': f'bb_auto_{i}_{int(datetime.now().timestamp())}',
                'company': company,
                'price': float(price) if price else 0,
                'cmp': float(cmp) if cmp else 0,
                'method': 'Tender Offer',
                'recordDate': '',
                'dateRange': f"{start_date} → {end_date}",
                'startDate': start_date,
                'endDate': end_date,
                'ratioX': None,
                'ratioY': None,
                'holding': 0,
                'isExpired': is_date_expired(end_date)
            })
    
    return dashboard_ofs, dashboard_bb

def is_date_expired(date_str):
    """Check if a date string represents a date in the past"""
    if not date_str:
        return False
    
    try:
        # Handle different date formats from the scanner
        import re
        from datetime import datetime
        
        # Try DD-MM-YYYY format first (buyback dates)
        if re.match(r'\d{2}-\d{2}-\d{4}', date_str):
            date_obj = datetime.strptime(date_str, '%d-%m-%Y')
        # Try "Month DD" format (OFS dates)
        elif 'July' in date_str:
            # Extract day number if present
            day_match = re.search(r'(\d+)', date_str)
            if day_match:
                day = int(day_match.group(1))
                date_obj = datetime(2026, 7, day)  # Assuming current year
            else:
                return False
        else:
            return False
        
        # Compare with today
        today = datetime.now()
        return date_obj.date() < today.date()
        
    except Exception:
        return False

def generate_auto_populate_script(ofs_data, bb_data):
    """Generate JavaScript that auto-populates the dashboard"""
    
    script = f"""
// Auto-generated data from OFS Buyback Scanner - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
// This script populates the dashboard with live data

(function() {{
    console.log('Loading live OFS and Buyback data...');
    
    // Auto-populate with live data
    const liveOfsData = {json.dumps(ofs_data, indent=2)};
    const liveBbData = {json.dumps(bb_data, indent=2)};
    
    // Wait for page load
    if (document.readyState === 'loading') {{
        document.addEventListener('DOMContentLoaded', populateWithLiveData);
    }} else {{
        populateWithLiveData();
    }}
    
    function populateWithLiveData() {{
        try {{
            // Merge with existing data (don't overwrite user entries)
            const existingOfs = JSON.parse(localStorage.getItem('ofs-entries') || '[]');
            const existingBb = JSON.parse(localStorage.getItem('buyback-entries') || '[]');
            
            // Remove old auto entries
            const filteredOfs = existingOfs.filter(e => !e.id.startsWith('ofs_auto_'));
            const filteredBb = existingBb.filter(e => !e.id.startsWith('bb_auto_'));
            
            // Add new live data
            const mergedOfs = [...filteredOfs, ...liveOfsData];
            const mergedBb = [...filteredBb, ...liveBbData];
            
            // Save to localStorage
            localStorage.setItem('ofs-entries', JSON.stringify(mergedOfs));
            localStorage.setItem('buyback-entries', JSON.stringify(mergedBb));
            
            // Reload the dashboard if functions are available
            if (typeof loadAll === 'function') {{
                loadAll();
            }}
            
            console.log(`Loaded ${{liveOfsData.length}} OFS and ${{liveBbData.length}} Buyback entries`);
            
        }} catch(e) {{
            console.error('Failed to populate dashboard:', e);
        }}
    }}
}})();
"""
    return script

def main():
    print("🔄 Fetching live OFS & Buyback data...")
    
    # Get structured data from scanner
    ofs_rows, bb_rows = parse_scanner_data()
    
    print(f"📊 Found {len(ofs_rows)} OFS and {len(bb_rows)} Buyback entries")
    
    # Convert to dashboard format
    dashboard_ofs, dashboard_bb = convert_to_dashboard_format(ofs_rows, bb_rows)
    
    # Generate auto-populate script
    script = generate_auto_populate_script(dashboard_ofs, dashboard_bb)
    
    # Write the script
    with open('dashboard_data.js', 'w') as f:
        f.write(script)
    
    print(f"✅ Generated dashboard_data.js")
    print(f"📄 Include this in your dashboard: <script src='dashboard_data.js'></script>")
    print(f"🌐 Or visit: http://localhost:8000/ofs-buyback-radar.html")

if __name__ == "__main__":
    main()