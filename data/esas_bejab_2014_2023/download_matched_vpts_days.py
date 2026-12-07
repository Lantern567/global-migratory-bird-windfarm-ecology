from __future__ import annotations

import concurrent.futures as cf
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd


OUT = Path(__file__).resolve().parent
API = "https://esas.ices.dk/api"
VPTS_ROOT = OUT / "原始VPTS逐日"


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


def fetch_sample(cid):
    url = f"{API}/getSampleRecords?CampaignID={cid}&limit=10000&offset=0"
    return cid, url, get_json(url)["results"]


obs = pd.read_csv(OUT / "ESAS_BE_2020_2023_birds_at_BEJAB_5_35km.csv", dtype={"campaignID": str})
ring_pos = pd.read_csv(OUT / "ESAS_BE_positions_5_35km_BEJAB.csv", dtype={"campaignID": str})
ring_pos = ring_pos[ring_pos["campaign_year"].astype(int).between(2020, 2023)]
candidate_ids = sorted(ring_pos["campaignID"].unique())

samples, sample_errors = [], []
with cf.ThreadPoolExecutor(max_workers=6) as pool:
    futures = {pool.submit(fetch_sample, cid): cid for cid in candidate_ids}
    for future in cf.as_completed(futures):
        try:
            samples.append(future.result())
        except Exception as exc:
            sample_errors.append({"campaignID": futures[future], "error": repr(exc)})
sample_rows = [row for _, _, records in samples for row in records]
(OUT / "ESAS_BE_candidate_samples_2020_2023.json").write_text(json.dumps(sample_rows, ensure_ascii=False, indent=2), encoding="utf-8")
pd.DataFrame(sample_rows).to_csv(OUT / "ESAS_BE_candidate_samples_2020_2023.csv", index=False, encoding="utf-8-sig")

bird = obs[obs["is_bird"].astype(str).str.lower().eq("true")]
dates = sorted(bird["campaign_date"].dropna().astype(str).unique())


def download_day(date):
    year, month, day = date.split("-")
    folder = VPTS_ROOT / year
    folder.mkdir(parents=True, exist_ok=True)
    name = f"bejab_vpts_{year}{month}{day}.csv"
    target = folder / name
    url = f"https://aloftdata.s3-eu-west-1.amazonaws.com/baltrad/daily/bejab/{year}/{name}"
    if target.exists() and target.stat().st_size > 0:
        return {"date": date, "status": "EXISTS", "bytes": target.stat().st_size, "url": url}
    part = target.with_suffix(target.suffix + ".part")
    try:
        req = Request(url, headers={"User-Agent": "research-data-audit/1.0"})
        with urlopen(req, timeout=120) as response, part.open("wb") as f:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                f.write(chunk)
        if part.stat().st_size == 0:
            raise RuntimeError("empty file")
        part.replace(target)
        return {"date": date, "status": "DOWNLOADED", "bytes": target.stat().st_size, "url": url}
    except Exception as exc:
        if part.exists():
            part.unlink(missing_ok=True)
        return {"date": date, "status": "FAILED", "error": repr(exc), "url": url}


downloads = []
with cf.ThreadPoolExecutor(max_workers=4) as pool:
    futures = [pool.submit(download_day, date) for date in dates]
    for future in cf.as_completed(futures):
        downloads.append(future.result())
downloads.sort(key=lambda x: x["date"])
summary = {
    "source": "Aloft BALTRAD daily VPTS public bucket",
    "url_pattern": "https://aloftdata.s3-eu-west-1.amazonaws.com/baltrad/daily/bejab/YYYY/bejab_vpts_YYYYMMDD.csv",
    "survey_dates_requested": len(dates),
    "survey_dates_downloaded_or_existing": sum(x["status"] in {"DOWNLOADED", "EXISTS"} for x in downloads),
    "survey_dates_unavailable": [x for x in downloads if x["status"] == "FAILED"],
    "candidate_sample_records": len(sample_rows),
    "sample_metadata_query_failures": sample_errors,
    "sampling_methods": pd.Series([x.get("samplingMethod") for x in sample_rows]).value_counts(dropna=False).to_dict(),
    "platform_classes": pd.Series([x.get("platformClass") for x in sample_rows]).value_counts(dropna=False).to_dict(),
    "transect_width_m": pd.Series([x.get("transectWidth") for x in sample_rows]).value_counts(dropna=False).to_dict(),
    "primary_sampling": pd.Series([x.get("primarySampling") for x in sample_rows]).value_counts(dropna=False).to_dict(),
    "downloads": downloads,
}
(OUT / "matched_VPTS_download_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2))
