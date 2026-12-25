"""Build data/historical/tests.csv from the Cricsheet men's Test archive.

    python -I tools/build_history.py path/to/tests_male_json.zip

Source: https://cricsheet.org/downloads/tests_male_json.zip (Open Data Commons
Attribution License 1.0, https://cricsheet.org/register/). Only the match header
("info") of each file is read: teams, dates, venue, city and outcome. Nothing is
inferred except the host country, which is looked up from the venue below; a venue
that is not in the table is an error, so no match is silently mis-assigned.

The script does not import the wtc package and writes nothing but the CSV and a
small metadata file next to it.
"""

import csv
import hashlib
import json
import sys
import zipfile
from pathlib import Path

CODES = {
    "Australia": "AUS", "Bangladesh": "BAN", "England": "ENG", "India": "IND",
    "New Zealand": "NZ", "Pakistan": "PAK", "South Africa": "SA", "Sri Lanka": "SL",
    "West Indies": "WI",
}

FIRST_YEAR = "2010"

# Host board for each city (or, when Cricsheet gives no city, a venue keyword).
# "NEU" = neutral venue (UAE hosted Pakistan's "home" Tests 2010-2019).
HOST = {
    "AUS": ["Adelaide", "Brisbane", "Canberra", "Darwin", "Hobart", "Mackay", "Melbourne",
            "Perth", "Sydney", "Cairns"],
    "BAN": ["Chattogram", "Chittagong", "Dhaka", "Fatullah", "Khulna", "Mirpur", "Sylhet"],
    "ENG": ["Birmingham", "Cardiff", "Chester-le-Street", "Leeds", "London", "Manchester",
            "Nottingham", "Southampton", "Bristol"],
    "IND": ["Ahmedabad", "Bangalore", "Bengaluru", "Chandigarh", "Mohali", "Chennai", "Delhi",
            "Dharamsala", "Guwahati", "Hyderabad", "Indore", "Kanpur", "Kolkata", "Lucknow",
            "Mumbai", "Nagpur", "Pune", "Rajkot", "Ranchi", "Visakhapatnam", "Cuttack"],
    "NZ": ["Auckland", "Christchurch", "Dunedin", "Hamilton", "Mount Maunganui", "Napier",
           "Wellington", "Nelson"],
    "PAK": ["Karachi", "Lahore", "Multan", "Rawalpindi", "Faisalabad"],
    "SA": ["Bloemfontein", "Cape Town", "Centurion", "Durban", "East London", "Gqeberha",
           "Johannesburg", "Port Elizabeth", "Potchefstroom", "Paarl"],
    "SL": ["Colombo", "Galle", "Kandy", "Pallekele"],
    "WI": ["St George's", "Antigua", "Barbados", "Bridgetown", "Dominica", "Grenada",
           "Gros Islet", "Jamaica", "Kingston", "North Sound", "Port of Spain", "Providence",
           "Roseau", "St Lucia", "St Vincent", "Tarouba", "Trinidad", "Guyana", "Basseterre",
           "St Kitts"],
    "NEU": ["Abu Dhabi", "Dubai", "Sharjah"],
}
VENUE_KEYWORDS = {
    "Adelaide Oval": "AUS", "Melbourne Cricket Ground": "AUS", "Perth Stadium": "AUS",
    "Sydney Cricket Ground": "AUS", "Brisbane Cricket Ground": "AUS", "Bellerive Oval": "AUS",
    "Galle International Stadium": "SL", "Pallekele International Cricket Stadium": "SL",
    "Dubai International Cricket Stadium": "NEU", "Sharjah Cricket Stadium": "NEU",
    "Sheikh Zayed Stadium": "NEU",
}
CITY_HOST = {city: host for host, cities in HOST.items() for city in cities}


def host_of(city, venue):
    if city and city in CITY_HOST:
        return CITY_HOST[city]
    for key, host in VENUE_KEYWORDS.items():
        if venue and venue.startswith(key):
            return host
    raise SystemExit(f"Unmapped venue: city={city!r} venue={venue!r}; add it to HOST")


def main(zip_path, out_dir):
    raw = Path(zip_path).read_bytes()
    z = zipfile.ZipFile(zip_path)
    rows = []
    for name in sorted(z.namelist()):
        if not name.endswith(".json"):
            continue
        info = json.loads(z.read(name))["info"]
        teams = info["teams"]
        if not all(t in CODES for t in teams):
            continue
        start = info["dates"][0]
        if start < FIRST_YEAR:
            continue
        a, b = (CODES[t] for t in teams)
        host = host_of(info.get("city"), info.get("venue"))
        if host not in (a, b):
            host = "NEU"  # UAE, or a third country (e.g. the WTC finals in England)
        o = info.get("outcome", {})
        if "winner" in o:
            result = CODES[o["winner"]]
        else:
            result = o.get("result", "unknown").replace(" ", "_")  # draw, tie, no_result
        home, away = (a, b) if host in ("NEU", a) else (b, a)
        rows.append(
            dict(cricsheet_id=name[:-5], start=start, end=info["dates"][-1], home=home,
                 away=away, neutral=int(host == "NEU"), result=result,
                 venue=info.get("venue", ""), city=info.get("city") or "")
        )
    rows.sort(key=lambda r: (r["start"], r["cricsheet_id"]))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "tests.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    meta = {
        "source": "https://cricsheet.org/downloads/tests_male_json.zip",
        "licence": "Open Data Commons Attribution License 1.0 (Cricsheet)",
        "archive_sha256": hashlib.sha256(raw).hexdigest(),
        "first_year": FIRST_YEAR,
        "matches": len(rows),
        "latest_start": rows[-1]["start"],
        "filter": "men's Tests between the nine WTC 2025-27 teams",
        "home_rule": "host board from city/venue table in tools/build_history.py; "
        "UAE venues and third-country venues (WTC finals) are neutral "
        "(neutral=1, home/away order arbitrary)",
    }
    (out / "tests_meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "data/historical")
