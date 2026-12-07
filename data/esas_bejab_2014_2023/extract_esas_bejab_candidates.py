from __future__ import annotations

import concurrent.futures as cf
import json
import math
import time
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd


OUT = Path(__file__).resolve().parent
API = "https://esas.ices.dk/api"
RADAR_LON, RADAR_LAT = 3.0642, 51.1917  # BEJAB/Jabbeke, OPERA metadata
R_KM = 6371.0088
YEARS = ",".join(map(str, range(2008, 2024)))


def get_json(url: str, tries: int = 4):
    last = None
    for attempt in range(tries):
        try:
            req = Request(url, headers={"User-Agent": "research-data-audit/1.0"})
            with urlopen(req, timeout=90) as response:
                return json.load(response)
        except Exception as exc:
            last = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"GET failed: {url}: {last}")


def haversine(lon, lat):
    lon1, lat1 = math.radians(RADAR_LON), math.radians(RADAR_LAT)
    lon2, lat2 = math.radians(float(lon)), math.radians(float(lat))
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * R_KM * math.asin(math.sqrt(a))


campaign_url = f"{API}/getCampaignRecords?country=BE&year={YEARS}&dataAccess=Public&limit=10000&offset=0"
campaign_payload = get_json(campaign_url)
campaigns = campaign_payload["results"]
(OUT / "ESAS_BE_public_campaigns_2008_2023.json").write_text(
    json.dumps({"request_url": campaign_url, **campaign_payload}, ensure_ascii=False, indent=2), encoding="utf-8"
)


def fetch_positions(campaign):
    campaign_id = campaign["campaignID"]
    url = f"{API}/getPositionRecords?CampaignID={campaign_id}&limit=10000&offset=0"
    payload = get_json(url)
    return campaign_id, url, payload["results"]


position_results = []
failures = []
with cf.ThreadPoolExecutor(max_workers=6) as pool:
    futures = {pool.submit(fetch_positions, c): c for c in campaigns}
    for future in cf.as_completed(futures):
        try:
            position_results.append(future.result())
        except Exception as exc:
            failures.append({"campaignID": futures[future]["campaignID"], "error": repr(exc)})

position_results.sort(key=lambda x: x[0])
with (OUT / "ESAS_BE_public_positions_2008_2023.jsonl").open("w", encoding="utf-8") as f:
    for campaign_id, url, records in position_results:
        for record in records:
            record["campaign_id_source"] = campaign_id
            f.write(json.dumps({"campaignID": campaign_id, "record": record}, ensure_ascii=False) + "\n")

rows = [record for _, _, records in position_results for record in records]
df = pd.DataFrame(rows)
if not df.empty:
    df["radar_distance_km"] = [haversine(x, y) for x, y in zip(df.longitude, df.latitude)]
    df["campaign_date"] = df["campaignID"].map({c["campaignID"]: c["startDate"] for c in campaigns})
    df["campaign_year"] = df["campaign_date"].str[:4]
    df["within_5_35km"] = df["radar_distance_km"].between(5, 35, inclusive="both")
    df.to_csv(OUT / "ESAS_BE_all_public_positions_with_radar_distance.csv", index=False, encoding="utf-8-sig")
    df[df["within_5_35km"]].to_csv(OUT / "ESAS_BE_positions_5_35km_BEJAB.csv", index=False, encoding="utf-8-sig")

candidate_campaigns = sorted(df.loc[df["within_5_35km"], "campaignID"].astype(str).unique()) if not df.empty else []
campaign_by_id = {str(c["campaignID"]): c for c in campaigns}
candidate_meta = [campaign_by_id[x] for x in candidate_campaigns]
(OUT / "ESAS_BE_candidate_campaigns_5_35km.json").write_text(json.dumps(candidate_meta, ensure_ascii=False, indent=2), encoding="utf-8")

summary = {
    "api_campaign_request": campaign_url,
    "public_campaign_count": len(campaigns),
    "campaigns_with_positions_fetched": len(position_results),
    "position_query_failures": failures,
    "position_records_fetched": len(rows),
    "positions_5_35km_BEJAB": int(df["within_5_35km"].sum()) if not df.empty else 0,
    "candidate_campaign_count": len(candidate_meta),
    "candidate_campaigns_by_year": pd.Series([x["startDate"][:4] for x in candidate_meta]).value_counts().sort_index().to_dict(),
    "note": "ESAS position time is UTC per official data model; candidate status is spatial only pending bird-record and VPTS temporal matching.",
}
(OUT / "candidate_inventory_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))
