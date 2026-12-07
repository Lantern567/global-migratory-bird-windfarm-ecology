from __future__ import annotations

import concurrent.futures as cf
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd


OUT = Path(__file__).resolve().parent
API = "https://esas.ices.dk/api"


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


campaigns = json.loads((OUT / "ESAS_BE_public_campaigns_2008_2023.json").read_text(encoding="utf-8"))["results"]
pos = pd.read_csv(OUT / "ESAS_BE_positions_5_35km_BEJAB.csv", dtype={"campaignID": str, "positionID": str})
meta = {str(c["campaignID"]): c for c in campaigns}
pos = pos[pos["campaign_year"].astype(int).between(2020, 2023)].copy()
candidate_ids = sorted(pos["campaignID"].astype(str).unique())
pos_keys = set(zip(pos["campaignID"].astype(str), pos["positionID"].astype(str)))


def fetch_observations(campaign_id):
    url = f"{API}/getObservationRecords?CampaignID={campaign_id}&limit=10000&offset=0"
    payload = get_json(url)
    return campaign_id, url, payload["results"]


all_results, errors = [], []
with cf.ThreadPoolExecutor(max_workers=6) as pool:
    futures = {pool.submit(fetch_observations, cid): cid for cid in candidate_ids}
    for future in cf.as_completed(futures):
        try:
            all_results.append(future.result())
        except Exception as exc:
            errors.append({"campaignID": futures[future], "error": repr(exc)})

all_results.sort(key=lambda x: x[0])
records = []
with (OUT / "ESAS_BE_candidate_observations_2020_2023_raw.jsonl").open("w", encoding="utf-8") as f:
    for cid, url, rows in all_results:
        for row in rows:
            key = (str(cid), str(row.get("positionID", "")))
            if key not in pos_keys:
                continue
            row["campaign_date"] = meta[str(cid)]["startDate"]
            f.write(json.dumps({"campaignID": str(cid), "record": row}, ensure_ascii=False) + "\n")
            records.append(row)

obs = pd.DataFrame(records)
position_keys = pos[["campaignID", "positionID", "time", "latitude", "longitude", "area", "distance", "radar_distance_km"]].copy()
for col in ["campaignID", "positionID"]:
    position_keys[col] = position_keys[col].astype(str)
obs["campaignID"] = obs["campaignID"].astype(str)
obs["positionID"] = obs["positionID"].astype(str)
joined = obs.merge(position_keys, on=["campaignID", "positionID"], how="left", validate="many_to_one")
joined["campaign_date"] = joined["campaign_date"].astype(str)
joined["datetime_utc"] = pd.to_datetime(joined["campaign_date"] + " " + joined["time"], utc=True, errors="coerce")
joined["count"] = pd.to_numeric(joined["count"], errors="coerce").fillna(0)
joined["area"] = pd.to_numeric(joined["area"], errors="coerce")
joined["behaviour"] = joined["behaviour"].fillna("").astype(str)
joined["flight_behaviour"] = joined["behaviour"].isin(["113", "114", "117"])
joined["transect"] = joined["transect"].astype(str).str.lower().isin(["true", "1"])
joined["is_bird"] = ~joined["speciesScientificName"].fillna("").str.contains(
    r"Phocoena|Phocidae|Mammalia|Halichoerus|Lagenorhynchus|Delphinidae|Cetacea|Pinnipedia", case=False, regex=True
)
joined.to_csv(OUT / "ESAS_BE_2020_2023_birds_at_BEJAB_5_35km.csv", index=False, encoding="utf-8-sig")

bird = joined[joined["is_bird"]].copy()
summary = {
    "campaigns_with_positions_in_ring_2020_2023": len(candidate_ids),
    "campaigns_observation_calls_completed": len(all_results),
    "observation_query_failures": errors,
    "position_observations_in_ring": len(joined),
    "bird_observation_records_in_ring": int(bird.shape[0]),
    "individual_count_all_bird_records": float(bird["count"].sum()),
    "flight_behaviour_records_bird": int(bird["flight_behaviour"].sum()),
    "flight_behaviour_individuals_bird": float(bird.loc[bird["flight_behaviour"], "count"].sum()),
    "flight_behaviour_records_on_transect": int((bird["flight_behaviour"] & bird["transect"]).sum()),
    "flight_behaviour_individuals_on_transect": float(bird.loc[bird["flight_behaviour"] & bird["transect"], "count"].sum()),
    "campaigns_with_any_ring_birds": int(bird["campaignID"].nunique()),
    "campaign_dates_with_any_ring_birds": int(bird["campaign_date"].nunique()),
    "records_by_behaviour": bird.groupby("behaviour", dropna=False).agg(records=("count", "size"), individuals=("count", "sum")).reset_index().to_dict("records"),
    "records_by_year": bird.groupby(bird["campaign_date"].str[:4]).agg(records=("count", "size"), individuals=("count", "sum"), campaigns=("campaignID", "nunique")).reset_index().rename(columns={"campaign_date": "year"}).to_dict("records"),
    "note": "Individual counts are field-survey detections, not unique seasonal migrants. Flight filter uses ESAS behaviour codes 113 active migration, 114 flying off, 117 flying; ESAS position time is UTC. This is spatial/temporal screening pending VPTS matching.",
}
(OUT / "ESAS_BE_observation_inventory_2020_2023.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))
