"""
Dockspot.se scraper tool
Checks marina/guest harbour availability.
No official API exists – uses HTTP scraping.
"""

import urllib.request
import urllib.parse
import json
import re

DOCKSPOT_BASE = "https://www.dockspot.se"

# Popular marinas in Stockholm area with their Dockspot IDs (approximate)
KNOWN_HARBOURS = {
    "vaxholm":        "vaxholm-gasthamn",
    "sandhamn":       "sandhamns-gasthamn",
    "furusund":       "furusunds-gasthamn",
    "nynashamn":      "nynashamns-gasthamn",
    "baggensfjarden": "baggensfjarden",
    "bullandö":       "bullandö-marina",
    "saltsjobaden":   "saltsjöbadens-gasthamn",
}

def search_harbours(query: str) -> dict:
    """
    Search for harbours on Dockspot matching a name or location.
    Returns a list of harbours with names and URLs for further lookup.
    """
    encoded = urllib.parse.quote(query)
    url = f"{DOCKSPOT_BASE}/hamnar?search={encoded}"

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        return {"error": f"Kunde inte nå Dockspot: {e}"}

    # Extract harbour names and links from HTML
    harbours = []
    pattern = r'href="(/hamnar/[^"]+)"[^>]*>([^<]{3,80})</a>'
    for match in re.finditer(pattern, html):
        path, name = match.group(1), match.group(2).strip()
        if name and "/hamnar/" in path:
            harbours.append({"namn": name, "url": DOCKSPOT_BASE + path})

    # Deduplicate
    seen = set()
    unique = []
    for h in harbours:
        if h["url"] not in seen:
            seen.add(h["url"])
            unique.append(h)

    return {"sökning": query, "hamnar": unique[:10]}


def check_availability(harbour_url: str) -> dict:
    """
    Scrape a specific harbour page on Dockspot to check availability info.
    Pass a full URL like https://www.dockspot.se/hamnar/vaxholm-gasthamn
    """
    try:
        req = urllib.request.Request(harbour_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        return {"error": f"Kunde inte hämta hamninfo: {e}"}

    result = {"url": harbour_url}

    # Extract harbour name
    name_match = re.search(r'<h1[^>]*>([^<]+)</h1>', html)
    if name_match:
        result["namn"] = name_match.group(1).strip()

    # Look for availability indicators
    avail_patterns = [
        (r'(\d+)\s*(?:lediga|ledig)\s*plats', "lediga_platser"),
        (r'(?:full|fullbelagd|inga lediga)', "status_full"),
        (r'(?:öppen|open)', "status_open"),
    ]
    for pattern, key in avail_patterns:
        m = re.search(pattern, html, re.IGNORECASE)
        if m:
            result[key] = m.group(0).strip() if key != "lediga_platser" else int(m.group(1))

    # Extract phone/contact
    phone = re.search(r'(?:tel|telefon)[:\s]*([0-9\-\s+]{8,20})', html, re.IGNORECASE)
    if phone:
        result["telefon"] = phone.group(1).strip()

    # Booking link
    book = re.search(r'href="([^"]*boka[^"]*)"', html, re.IGNORECASE)
    if book:
        url = book.group(1)
        result["bokningslank"] = url if url.startswith("http") else DOCKSPOT_BASE + url

    if len(result) <= 2:
        result["info"] = "Sidan laddades men ingen strukturerad tillgänglighetsinformation hittades. Besök sidan manuellt."

    return result
