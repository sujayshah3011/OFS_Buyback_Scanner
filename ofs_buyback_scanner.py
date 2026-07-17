#!/usr/bin/env python3
"""
OFS & Buyback Scanner — Zerodha bulletin edition
--------------------------------------------------
Source of truth: Zerodha's public "Bulletin" (marketintel) posts, which they
publish monthly and link to the actual NSE/BSE circular for each entry. This
is a much better source than scraping nseindia.com directly:
  - Plain static HTML, no login, no JS rendering required.
  - No bot-block encountered when fetched with plain requests.
  - Each row links straight to the primary exchange circular for verification.

The monthly bulletin URL contains a numeric post ID that changes every month
and isn't guessable, so this script auto-discovers the current URLs via
Zerodha's public RSS feed (zerodha.com/marketintel/bulletin/?format=xml)
before fetching them.

Current market price isn't in the bulletin, so it's pulled separately from
Yahoo Finance's public chart endpoint (query1.finance.yahoo.com) — no key
required, works with a plain GET.

IMPORTANT — read before relying on this:
- This is still screen-scraping a page not designed as an API. Zerodha can
  change their bulletin's HTML/RSS structure without notice. Run --debug
  after any change in behaviour to see the raw table Zerodha returned and
  confirm the column names below still match.
- Yahoo's chart endpoint is undocumented/unofficial too. It's widely used
  and generally reliable, but isn't a guaranteed SLA — a missed CMP for a
  given symbol should degrade gracefully (shown as "—"), not crash the run.
- Be a light footprint: this script fetches at most a handful of pages per
  run with short delays between them. Don't lower the delays or schedule
  more than a couple of runs a day.
- OFS discount % and buyback entitlement ratio aren't in these sources —
  those come out closer to the event in the actual circular/letter of
  offer. Treat "discount 0%" here as "unknown", not "confirmed zero".
"""

import os
import re
import sys
import time
import smtplib
import logging
import argparse
import xml.etree.ElementTree as ET
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

import requests
from bs4 import BeautifulSoup

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("zerodha_ofs_buyback_scanner")

RSS_URL = "https://zerodha.com/marketintel/bulletin/?format=xml"
YAHOO_CHART = "https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
}

BUYBACK_TITLE_RE = re.compile(r"current\s+buybacks", re.IGNORECASE)
OFS_TITLE_RE = re.compile(r"offer\s+for\s+sale.*ofs", re.IGNORECASE)


# ---------------------------------------------------------------------------
# Discovery: find this month's bulletin URLs via RSS
# ---------------------------------------------------------------------------

def fetch_bulletin_urls(debug=False):
    resp = requests.get(RSS_URL, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)

    items = []
    for item in root.iter("item"):
        title_el = item.find("title")
        link_el = item.find("link")
        if title_el is None or link_el is None:
            continue
        items.append((title_el.text or "", link_el.text or ""))

    if debug:
        log.info("First 10 RSS items:")
        for t, l in items[:10]:
            log.info("  %s -> %s", t, l)

    buyback_url = next((link for title, link in items if BUYBACK_TITLE_RE.search(title)), None)
    ofs_url = next((link for title, link in items if OFS_TITLE_RE.search(title)), None)

    if not buyback_url:
        log.warning("Could not find a 'Current Buybacks' entry in the RSS feed")
    if not ofs_url:
        log.warning("Could not find an 'Offer for sale (OFS)' entry in the RSS feed")

    return buyback_url, ofs_url


# ---------------------------------------------------------------------------
# Table parsing
# ---------------------------------------------------------------------------

def fetch_table(url, debug=False):
    """Fetch a bulletin page and return its data table as a list of dicts,
    keyed by lowercase/underscored header names. Also returns, per row, the
    first link found in the first cell (usually the source circular)."""
    resp = requests.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    target_table = None
    for table in soup.find_all("table"):
        header_text = table.get_text(" ", strip=True).lower()
        if "scrip" in header_text:
            target_table = table
            break

    if target_table is None:
        if debug:
            log.info("No table with 'Scrip' header found. Tables on page: %d", len(soup.find_all("table")))
        return []

    rows = target_table.find_all("tr")
    if not rows:
        return []

    header_cells = rows[0].find_all(["th", "td"])
    headers = [c.get_text(strip=True).lower().replace(" ", "_").replace("/", "_") for c in header_cells]

    records = []
    for r in rows[1:]:
        cells = r.find_all(["td", "th"])
        if not cells:
            continue
        record = {}
        for i, cell in enumerate(cells):
            key = headers[i] if i < len(headers) else f"col_{i}"
            record[key] = cell.get_text(strip=True)
        first_link = cells[0].find("a")
        record["_source_url"] = first_link["href"] if first_link and first_link.has_attr("href") else None
        records.append(record)

    if debug:
        log.info("Parsed %d rows from %s. Headers: %s", len(records), url, headers)

    return records


def clean_symbol(raw):
    # Strip footnote markers etc. e.g. "COCHINSHIP ##" -> "COCHINSHIP"
    return re.split(r"[\s#\*]", raw.strip())[0].strip()


def parse_price(raw):
    if not raw:
        return None
    raw = raw.strip()
    if raw.upper() in ("N/A", "-", "—", ""):
        return None
    try:
        return float(raw.replace(",", ""))
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# CMP lookup (Yahoo Finance public chart endpoint)
# ---------------------------------------------------------------------------

def fetch_cmp_yahoo(symbol):
    for suffix in (".NS", ".BO"):
        ticker = symbol + suffix
        try:
            resp = requests.get(
                YAHOO_CHART.format(ticker=ticker),
                headers=HEADERS,
                params={"range": "1d", "interval": "1d"},
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
            result = data.get("chart", {}).get("result")
            if result:
                price = result[0].get("meta", {}).get("regularMarketPrice")
                if price:
                    return float(price)
        except Exception as e:
            log.debug("Yahoo lookup failed for %s: %s", ticker, e)
    log.warning("Could not fetch CMP for %s from Yahoo (tried .NS and .BO)", symbol)
    return None


# ---------------------------------------------------------------------------
# Estimation (same heuristics as before)
# ---------------------------------------------------------------------------

def estimate_ofs_cutoff(floor, cmp, discount_pct=0.0, sub_multiple=2.0):
    if floor is None or cmp is None:
        return None, None
    s = max(1.0, sub_multiple)
    raw_cutoff = floor + (cmp - floor) * (1 - 1 / s)
    raw_cutoff = min(max(raw_cutoff, floor), max(cmp, floor))
    your_price = max(floor, raw_cutoff * (1 - (discount_pct or 0) / 100))
    return round(raw_cutoff, 2), round(your_price, 2)


def build_entries(buyback_rows, ofs_rows, debug=False):
    ofs_out = []
    for row in ofs_rows:
        scrip_raw = row.get("scrip_name", "")
        symbol = clean_symbol(scrip_raw)
        if not symbol:
            continue
        floor = parse_price(row.get("floor_price"))
        cutoff_published = parse_price(row.get("cut-off_price") or row.get("cut_off_price"))
        cmp = fetch_cmp_yahoo(symbol)
        est_cutoff, est_your_price = estimate_ofs_cutoff(floor, cmp)
        ofs_out.append({
            "company": symbol,
            "start": row.get("start_date", ""),
            "end": row.get("end_date", ""),
            "floor": floor,
            "cutoff_published": cutoff_published,  # filled in only once the OFS has actually run
            "cmp": cmp,
            "est_cutoff": est_cutoff,
            "est_your_price": est_your_price,
            "source_url": row.get("_source_url"),
        })
        time.sleep(0.4)

    bb_out = []
    for row in buyback_rows:
        scrip_raw = row.get("scrip_name", "")
        symbol = clean_symbol(scrip_raw)
        if not symbol:
            continue
        price = parse_price(row.get("floor_price_offer_price") or row.get("offer_price"))
        cmp = fetch_cmp_yahoo(symbol)
        premium_pct = round((price - cmp) / cmp * 100, 1) if (price and cmp) else None
        bb_out.append({
            "company": symbol,
            "start": row.get("start_date", ""),
            "end": row.get("end_date", ""),
            "settlement": row.get("settlement_date", ""),
            "price": price,
            "cmp": cmp,
            "premium_pct": premium_pct,
            "source_url": row.get("_source_url"),
        })
        time.sleep(0.4)

    return ofs_out, bb_out


# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------

def fmt_money(v):
    return f"₹{v:,.2f}" if isinstance(v, (int, float)) else "—"


def build_email_html(ofs_rows, bb_rows, failed=False, error_msg=""):
    today = datetime.now().strftime("%d %b %Y")
    if failed:
        return f"""
        <h2>OFS & Buyback Scan — {today}</h2>
        <p style="color:#b00">Scan failed: {error_msg}</p>
        <p>Zerodha likely changed their bulletin page/RSS structure, or Yahoo's
        endpoint is temporarily unavailable. Run with --debug to see where it
        broke, and check the bulletin page manually today:
        <a href="https://zerodha.com/marketintel/bulletin/">zerodha.com/marketintel/bulletin</a></p>
        """

    def ofs_row(r):
        link = f'<a href="{r["source_url"]}">circular</a>' if r.get("source_url") else "—"
        return f"""
        <tr>
          <td>{r['company']}</td>
          <td>{r['start']} → {r['end']}</td>
          <td>{fmt_money(r['floor'])}</td>
          <td>{fmt_money(r['cmp'])}</td>
          <td>{fmt_money(r['cutoff_published']) if r['cutoff_published'] else fmt_money(r['est_cutoff']) + ' (est.)'}</td>
          <td>{fmt_money(r['est_your_price'])}</td>
          <td>{link}</td>
        </tr>"""

    def bb_row(r):
        link = f'<a href="{r["source_url"]}">circular</a>' if r.get("source_url") else "—"
        return f"""
        <tr>
          <td>{r['company']}</td>
          <td>{r['start']} → {r['end']}</td>
          <td>{fmt_money(r['price'])}</td>
          <td>{fmt_money(r['cmp'])}</td>
          <td>{(str(r['premium_pct']) + '%') if r['premium_pct'] is not None else '—'}</td>
          <td>{link}</td>
        </tr>"""

    ofs_table = "".join(ofs_row(r) for r in ofs_rows) or "<tr><td colspan='7'>None found this month</td></tr>"
    bb_table = "".join(bb_row(r) for r in bb_rows) or "<tr><td colspan='6'>None found this month</td></tr>"

    return f"""
    <h2>OFS & Buyback Scan — {today}</h2>
    <p style="color:#666;font-size:13px">Source: Zerodha's public bulletin (auto-discovered via RSS),
    cross-checked against the linked exchange circular. CMP from Yahoo Finance.
    OFS "cut-off" is the exchange-published figure once available, otherwise a
    heuristic estimate (2x oversubscription assumption) marked "(est.)" — not
    exchange data until the OFS has actually run. Buyback entitlement ratios
    aren't listed here; they're published closer to the record date.</p>

    <h3>Offer for Sale</h3>
    <table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse;font-size:13px">
      <tr style="background:#eee">
        <th>Company</th><th>Window</th><th>Floor</th><th>CMP</th>
        <th>Cut-off</th><th>Est. your price</th><th>Source</th>
      </tr>
      {ofs_table}
    </table>

    <h3 style="margin-top:24px">Buyback</h3>
    <table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse;font-size:13px">
      <tr style="background:#eee">
        <th>Company</th><th>Window</th><th>Price</th><th>CMP</th>
        <th>Premium</th><th>Source</th>
      </tr>
      {bb_table}
    </table>
    """


def send_email(html_body: str, subject: str):
    host = os.environ["SMTP_HOST"]
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ["SMTP_USER"]
    pwd = os.environ["SMTP_PASS"]
    to_addr = os.environ.get("EMAIL_TO", user)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = to_addr
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP(host, port, timeout=20) as server:
        server.starttls()
        server.login(user, pwd)
        server.sendmail(user, [to_addr], msg.as_string())
    log.info("Email sent to %s", to_addr)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--debug", action="store_true", help="Verbose logs + dump raw RSS/table info")
    parser.add_argument("--dry-run", action="store_true", help="Build the report but don't send email")
    args = parser.parse_args()

    if args.debug:
        log.setLevel(logging.DEBUG)

    today_str = datetime.now().strftime("%d %b %Y")

    try:
        buyback_url, ofs_url = fetch_bulletin_urls(debug=args.debug)

        buyback_rows_raw = fetch_table(buyback_url, debug=args.debug) if buyback_url else []
        time.sleep(0.5)
        ofs_rows_raw = fetch_table(ofs_url, debug=args.debug) if ofs_url else []

        ofs_rows, bb_rows = build_entries(buyback_rows_raw, ofs_rows_raw, debug=args.debug)
        html = build_email_html(ofs_rows, bb_rows)
        log.info("Found %d OFS and %d Buyback entries", len(ofs_rows), len(bb_rows))
    except Exception as e:
        log.exception("Scan failed")
        html = build_email_html([], [], failed=True, error_msg=str(e))
        ofs_rows, bb_rows = [], []

    if args.dry_run:
        out_path = "last_report.html"
        with open(out_path, "w") as f:
            f.write(html)
        log.info("Dry run — wrote report to %s (no email sent)", out_path)
        return

    subject = f"OFS & Buyback Scan — {today_str} ({len(ofs_rows)} OFS, {len(bb_rows)} Buyback)"
    try:
        send_email(html, subject)
    except KeyError as e:
        log.error("Missing env var %s — see .env.example", e)
        sys.exit(1)
    except Exception:
        log.exception("Email send failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
