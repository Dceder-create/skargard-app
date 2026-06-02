"""
SMHI wind & weather tool
Fetches current wind speed, gusts, direction and temperature for any coordinate.
Uses SMHI Open Data API – no API key required.
"""

import urllib.request
import json
import math

# SMHI parameter IDs
PARAM_WIND_SPEED    = 4   # m/s
PARAM_WIND_GUST     = 21  # m/s
PARAM_WIND_DIR      = 3   # degrees
PARAM_TEMPERATURE   = 1   # °C
PARAM_PRECIPITATION = 5   # mm/h

SMHI_BASE = "https://opendata-download-metfcst.smhi.se/api/category/pmp3g/version/2"

# Named locations useful for Stockholm archipelago
LOCATIONS = {
    "stockholm":    (59.3293, 18.0686),
    "vaxholm":      (59.4030, 18.3540),
    "sandhamn":     (59.2890, 18.9130),
    "nynashamn":    (58.9040, 17.9480),
    "furusund":     (59.6660, 18.9170),
    "baggensfjard": (59.2500, 18.2200),
}

WIND_DIRECTIONS = [
    "N","NNO","NO","ONO","O","OSO","SO","SSO",
    "S","SSV","SV","VSV","V","VNV","NV","NNV"
]

def degrees_to_compass(deg: float) -> str:
    idx = round(deg / 22.5) % 16
    return WIND_DIRECTIONS[idx]

def beaufort(ms: float) -> str:
    scale = [
        (0.3,"0 – stiltje"), (1.5,"1 – nästan stiltje"), (3.3,"2 – svag vind"),
        (5.4,"3 – lätt bris"), (7.9,"4 – måttlig bris"), (10.7,"5 – frisk bris"),
        (13.8,"6 – hård vind"), (17.1,"7 – styv vind"), (20.7,"8 – hård kuling"),
        (24.4,"9 – storm"), (28.4,"10 – svår storm"), (32.6,"11 – våldsam storm"),
    ]
    for limit, label in scale:
        if ms <= limit:
            return label
    return "12 – orkan"

def get_wind(location: str = "stockholm", lat: float = None, lon: float = None) -> dict:
    """
    Get current wind forecast from SMHI.
    Pass either a named location or explicit lat/lon coordinates.
    Returns wind speed, gusts, direction, temperature and Beaufort scale.
    """
    if lat is None or lon is None:
        key = location.lower().replace("ö","o").replace("ä","a").replace("å","a")
        if key not in LOCATIONS:
            available = ", ".join(LOCATIONS.keys())
            return {"error": f"Okänd plats '{location}'. Tillgängliga: {available}. Ange lat/lon annars."}
        lat, lon = LOCATIONS[key]

    url = f"{SMHI_BASE}/geotype/point/lon/{lon:.4f}/lat/{lat:.4f}/data.json"
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read())
    except Exception as e:
        return {"error": f"Kunde inte hämta SMHI-data: {e}"}

    # First timeseries entry = closest forecast
    ts = data["timeSeries"][0]
    time_str = ts["validTime"]

    params = {p["name"]: p["values"][0] for p in ts["parameters"]}

    wind_ms   = params.get("ws", None)
    gust_ms   = params.get("gust", None)
    wind_dir  = params.get("wd", None)
    temp      = params.get("t", None)

    result = {
        "plats": location if (lat, lon) not in LOCATIONS.values() else location,
        "koordinater": {"lat": lat, "lon": lon},
        "tid": time_str,
        "vind_ms": wind_ms,
        "vind_beaufort": beaufort(wind_ms) if wind_ms is not None else None,
        "byvind_ms": gust_ms,
        "vindriktning_grader": wind_dir,
        "vindriktning": degrees_to_compass(wind_dir) if wind_dir is not None else None,
        "temperatur_c": temp,
    }
    return result


def format_wind_summary(data: dict) -> str:
    """Human-readable summary of wind data."""
    if "error" in data:
        return f"Fel: {data['error']}"
    return (
        f"Vind: {data['vind_ms']} m/s ({data['vind_beaufort']}), "
        f"byvind {data['byvind_ms']} m/s, "
        f"riktning {data['vindriktning']} ({data['vindriktning_grader']}°), "
        f"temperatur {data['temperatur_c']}°C"
    )
