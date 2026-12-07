from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent
VPTS = ROOT / "原始VPTS逐日"
OUT = ROOT

obs_new = pd.read_csv(OUT / "ESAS_BE_2020_2023_birds_at_BEJAB_5_35km.csv", dtype={"campaignID": str})
obs_old = pd.read_csv(OUT / "ESAS_BE_2014_2019_birds_at_BEJAB_5_35km.csv", dtype={"campaignID": str})
# Normalize the two ICES API extraction schemas before pooling years.
obs_old["is_bird"] = obs_old["bird"]
obs_old["observationDistance"] = obs_old["observationDistance"]
obs_old["transect"] = obs_old["transect"]
obs = pd.concat([obs_old, obs_new], ignore_index=True, sort=False)
pos = pd.read_csv(OUT / "ESAS_BE_positions_5_35km_BEJAB.csv", dtype={"campaignID": str})
samples = pd.concat([
    pd.read_csv(OUT / "ESAS_BE_candidate_samples_2014_2019.csv", dtype={"campaignID": str}),
    pd.read_csv(OUT / "ESAS_BE_candidate_samples_2020_2023.csv", dtype={"campaignID": str}),
], ignore_index=True, sort=False)
obs = obs[obs["campaign_date"].astype(str).str[:4].astype(int).between(2014, 2023)].copy()
pos = pos[pos["campaign_date"].astype(str).str[:4].astype(int).between(2014, 2023)].copy()
# Standardize boolean encodings; old files call the bird flag `bird`.
obs["is_bird"] = obs["is_bird"].astype(str).str.lower().isin(["true", "1", "t", "yes"])
obs["transect"] = obs["transect"].astype(str).str.lower().isin(["true", "1", "t", "yes"])

obs["datetime_utc"] = pd.to_datetime(obs["datetime_utc"], utc=True, errors="coerce")
obs["bin_utc"] = obs["datetime_utc"].dt.floor("15min")
pos["datetime_utc"] = pd.to_datetime(pos["campaign_date"].astype(str) + " " + pos["time"].astype(str), utc=True, errors="coerce")
pos["bin_utc"] = pos["datetime_utc"].dt.floor("15min")

# Campaign/date-level sampling metadata
meta = samples.copy()
meta["campaignID"] = meta["campaignID"].astype(str)
meta = meta[["campaignID", "samplingMethod", "platformClass", "transectWidth", "primarySampling"]].drop_duplicates("campaignID")
pos = pos.merge(meta, on="campaignID", how="left")

# The ESAS positional records are the survey effort denominator. Only birds in
# flight (ObservationDistance=F) and inside the standard transect count as the
# primary numerator; counts are not treated as unique individuals.
pos_effort = pos.dropna(subset=["bin_utc"]).groupby(["campaign_date", "bin_utc"], as_index=False).agg(
    surveyed_area_km2=("area", "sum"), survey_positions=("positionID", "nunique"),
    radar_distance_km=("radar_distance_km", "median"), campaigns=("campaignID", "nunique"))
bird = obs[obs["is_bird"].astype(str).str.lower().eq("true")].copy()
bird["flight"] = bird["observationDistance"].astype(str).str.upper().eq("F")
bird["in_transect"] = bird["transect"].astype(str).str.lower().eq("true")
bird["count"] = pd.to_numeric(bird["count"], errors="coerce").fillna(0)
bird["travelDirection"] = bird["travelDirection"].fillna("").astype(str).str.strip().str.upper()
flight = bird[bird["flight"] & bird["in_transect"]]
counts = flight.groupby(["campaign_date", "bin_utc"], as_index=False).agg(
    flight_birds_in_transect=("count", "sum"), flight_records=("observationID", "nunique"),
    directional_records=("travelDirection", lambda s: int(s.isin(["N", "NE", "E", "SE", "S", "SW", "W", "NW"]).sum())))
esas = pos_effort.merge(counts, on=["campaign_date", "bin_utc"], how="left")
esas[["flight_birds_in_transect", "flight_records", "directional_records"]] = esas[["flight_birds_in_transect", "flight_records", "directional_records"]].fillna(0)
esas["bird_count_per_km2_surveyed"] = np.where(esas["surveyed_area_km2"] > 0, esas["flight_birds_in_transect"] / esas["surveyed_area_km2"], np.nan)
esas["date"] = esas["campaign_date"].astype(str)

radar_parts = []
downloaded = []
for path in sorted(VPTS.glob("*/*.csv")):
    try:
        r = pd.read_csv(path)
        if not {"datetime", "height", "dens", "gap", "dd", "u", "v"}.issubset(r.columns):
            continue
        r["datetime"] = pd.to_datetime(r["datetime"], utc=True, errors="coerce")
        r["bin_utc"] = r["datetime"].dt.floor("15min")
        r["height"] = pd.to_numeric(r["height"], errors="coerce")
        r["dens"] = pd.to_numeric(r["dens"], errors="coerce")
        r["gap"] = r["gap"].astype(str).str.lower().isin(["true", "1", "t", "yes"])
        # Match the project's established VPTS integration convention: valid 200-m
        # layers from 0 to <2,000 m, excluding flagged angular gaps.
        r = r[(r["height"] >= 0) & (r["height"] < 2000) & (~r["gap"]) & r["dens"].notna() & (r["dens"] >= 0)].copy()
        r["date"] = r["datetime"].dt.strftime("%Y-%m-%d")
        if r.empty:
            continue
        layer = r.groupby(["date", "bin_utc", "height"], as_index=False).agg(
            dens=("dens", "mean"), u=("u", "mean"), v=("v", "mean"), dd=("dd", "mean"), valid_scans=("datetime", "nunique"))
        layer["dens_u"] = layer["dens"] * layer["u"]
        layer["dens_v"] = layer["dens"] * layer["v"]
        t = layer.groupby(["date", "bin_utc"], as_index=False).agg(
            integrated_density_birds_km2=("dens", lambda x: float(x.sum() * 0.2)),
            mean_volume_density_birds_km3=("dens", "mean"), valid_height_layers=("height", "nunique"),
            valid_layer_scans=("valid_scans", "sum"), dens_u=("dens_u", "sum"), dens_v=("dens_v", "sum"), dd=("dd", "mean"))
        t["u"] = np.where(t["integrated_density_birds_km2"] > 0, t["dens_u"] / (t["integrated_density_birds_km2"] / 0.2), np.nan)
        t["v"] = np.where(t["integrated_density_birds_km2"] > 0, t["dens_v"] / (t["integrated_density_birds_km2"] / 0.2), np.nan)
        t["radar_direction_deg"] = (np.degrees(np.arctan2(t["u"], t["v"])) + 360) % 360
        t["radar_source"] = path.name
        radar_parts.append(t)
        downloaded.append(path.name)
    except Exception as e:
        print(f"SKIP {path}: {e}")
radar = pd.concat(radar_parts, ignore_index=True) if radar_parts else pd.DataFrame()
matched = esas.merge(radar, on=["date", "bin_utc"], how="inner", suffixes=("_esas", "_radar"))
matched.to_csv(OUT / "ESAS_BEJAB_exact_15min_matched_bins_2014_2023.csv", index=False, encoding="utf-8-sig")
esas.to_csv(OUT / "ESAS_BEJAB_survey_effort_15min_2014_2023.csv", index=False, encoding="utf-8-sig")

# Direction comparison: ESAS cardinal directions are absolute; radar direction
# is derived from the east/north components of the biological velocity vector.
cardinal = {"N": 0, "NE": 45, "E": 90, "SE": 135, "S": 180, "SW": 225, "W": 270, "NW": 315}
dir_obs = bird[bird["flight"] & bird["travelDirection"].isin(cardinal)].copy()
dir_obs["esas_direction_deg"] = dir_obs["travelDirection"].map(cardinal)
dir_obs["date"] = dir_obs["campaign_date"].astype(str)
dir_obs["dir_x"] = np.cos(np.deg2rad(dir_obs["esas_direction_deg"])) * dir_obs["count"]
dir_obs["dir_y"] = np.sin(np.deg2rad(dir_obs["esas_direction_deg"])) * dir_obs["count"]
dir_bins = dir_obs.groupby(["date", "bin_utc"], as_index=False).agg(
    dir_x=("dir_x", "sum"), dir_y=("dir_y", "sum"),
    directional_bird_count=("count", "sum"), direction_records=("observationID", "nunique"))
dir_bins["esas_direction_deg"] = (np.rad2deg(np.arctan2(dir_bins["dir_y"], dir_bins["dir_x"])) + 360) % 360
direction_matched = dir_bins.merge(radar[["date", "bin_utc", "radar_direction_deg"]], on=["date", "bin_utc"], how="inner")
if len(direction_matched):
    raw_diff = (direction_matched["esas_direction_deg"] - direction_matched["radar_direction_deg"] + 180) % 360 - 180
    direction_matched["absolute_direction_difference_deg"] = raw_diff.abs()
direction_matched.to_csv(OUT / "ESAS_BEJAB_direction_matched_15min.csv", index=False, encoding="utf-8-sig")

def corr_summary(df):
    x = df["bird_count_per_km2_surveyed"].astype(float)
    y = df["integrated_density_birds_km2"].astype(float)
    valid = x.notna() & y.notna() & np.isfinite(x) & np.isfinite(y)
    if valid.sum() < 3:
        return {"n_bins": int(valid.sum()), "rho": None, "p": None}
    rho, p = spearmanr(x[valid], y[valid])
    return {"n_bins": int(valid.sum()), "rho": float(rho), "p": float(p)}

def cluster_bootstrap_ci(df, reps=3000, seed=20261031):
    x = df[["date", "bird_count_per_km2_surveyed", "integrated_density_birds_km2"]].dropna().copy()
    dates = x["date"].unique()
    if len(dates) < 3:
        return {"clusters": int(len(dates)), "reps": 0, "ci95": [None, None]}
    groups = {d: x[x.date == d] for d in dates}
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(reps):
        chosen = rng.choice(dates, size=len(dates), replace=True)
        b = pd.concat([groups[d] for d in chosen], ignore_index=True)
        if b["bird_count_per_km2_surveyed"].nunique() > 1 and b["integrated_density_birds_km2"].nunique() > 1:
            vals.append(float(spearmanr(b["bird_count_per_km2_surveyed"], b["integrated_density_birds_km2"]).statistic))
    return {"clusters": int(len(dates)), "reps": int(len(vals)),
            "ci95": [float(np.quantile(vals, .025)), float(np.quantile(vals, .975))] if vals else [None, None]}

summary = {
    "radar_station": "BEJAB",
    "spatial_filter": "ESAS observation positions 5-35 km from BEJAB",
    "primary_bird_filter": "bird records; ObservationDistance=F (flying); Transect=True",
    "time_match": "same UTC 15-minute bin; VPTS 0-<2000 m valid non-gap layers, 200-m layer integration",
    "campaigns_with_positions_2014_2023": int(pos.campaignID.nunique()),
    "distinct_survey_dates_with_birds": int(bird.campaign_date.nunique()),
    "surveyed_position_date_bins": int(len(esas)),
    "exactly_matched_bins_as_share_of_survey_bins": float(len(matched) / len(esas)) if len(esas) else None,
    "primary_flight_observation_records": int(len(flight)),
    "primary_flight_individual_counts_not_unique": float(flight["count"].sum()),
    "primary_flight_dates": int(flight.campaign_date.nunique()),
    "primary_flight_campaigns": int(flight.campaignID.nunique()),
    "vpts_days_available": len(downloaded),
    "matched_15min_bins": int(len(matched)),
    "matched_survey_dates": int(matched["date"].nunique()) if len(matched) else 0,
    "matched_flight_observation_records": int(matched["flight_records"].sum()) if len(matched) else 0,
    "matched_flight_counts_not_unique": float(matched["flight_birds_in_transect"].sum()) if len(matched) else 0,
    "median_valid_radar_height_layers_of_10": float(matched["valid_height_layers"].median()) if len(matched) else None,
    "matched_campaign_dates": int(matched[["date", "campaigns"]].drop_duplicates()["date"].nunique()) if len(matched) else 0,
    "survey effort and count correlations (exploratory, not calibration)": {
        "all same-time bins": corr_summary(matched),
        "all same-time bins; date-cluster bootstrap 95% CI": cluster_bootstrap_ci(matched),
        "bins with one or more in-transect flying bird records": corr_summary(matched[matched["flight_records"] > 0]) if len(matched) else {},
        "daily means": corr_summary(matched.groupby("date", as_index=False).agg(
            bird_count_per_km2_surveyed=("bird_count_per_km2_surveyed", "mean"), integrated_density_birds_km2=("integrated_density_birds_km2", "mean"))) if len(matched) else {},
    },
    "period-specific checks": {},
    "direction": {
        "matched_direction_bins": int(len(direction_matched)),
        "direction_record_counts": int(direction_matched["direction_records"].sum()) if len(direction_matched) else 0,
        "median_absolute_difference_deg": float(direction_matched["absolute_direction_difference_deg"].median()) if len(direction_matched) else None,
        "within_22_5_deg": float((direction_matched["absolute_direction_difference_deg"] <= 22.5).mean()) if len(direction_matched) else None,
        "within_45_deg": float((direction_matched["absolute_direction_difference_deg"] <= 45).mean()) if len(direction_matched) else None,
        "within_90_deg": float((direction_matched["absolute_direction_difference_deg"] <= 90).mean()) if len(direction_matched) else None,
        "caution": "Direction comparison is exploratory; ESAS travel direction semantics and reference frame require confirmation from ICES metadata, and radar vector is a bulk atmospheric profile rather than an individual track.",
    },
    "campaign sampling metadata": {
        "samplingMethod": meta["samplingMethod"].value_counts(dropna=False).to_dict(),
        "platformClass": meta["platformClass"].value_counts(dropna=False).to_dict(),
        "transectWidth_m": meta["transectWidth"].value_counts(dropna=False).to_dict(),
        "primarySampling": meta["primarySampling"].value_counts(dropna=False).to_dict(),
    },
    "ESAS definitions": {
        "samplingMethod_1": "ship-based transect with distance estimation and snapshot for flying birds",
        "platformClass_30": "ship",
        "transectWidth_m": "300",
        "ObservationDistance_F": "flying, no contact with water",
        "Count": "count or estimate, not corrected for distance; repeated position bins are not unique individuals",
    },
    "caveats": [
        "ESAS counts are survey detections/estimates in sampled transect bins, not unique seasonal migrants.",
        "The comparison is a regional radar–ship survey cross-check, not a site-specific ground-truth calibration for offshore farm 615/NLDHL.",
        "Survey lines within the radar annulus are not identical to each wind-farm footprint; do not use these counts directly as annual deaths.",
        "VPTS daily public files were unavailable for some survey dates; see historical_and_recent_VPTS_download_summary.json.",
        "No attempt is made to infer collision mortality from the ESAS/VPTS comparison alone.",
    ],
}
# Show whether the expanded archive changes the pattern across source periods.
for label, start, end in [("2014-2019", 2014, 2019), ("2020-2023", 2020, 2023), ("2014-2023", 2014, 2023)]:
    period = matched[pd.to_datetime(matched["date"]).dt.year.between(start, end)].copy()
    period_effort = esas[pd.to_datetime(esas["date"]).dt.year.between(start, end)].copy()
    summary["period-specific checks"][label] = {
        "survey_bins": int(len(period_effort)),
        "matched_bins": int(len(period)),
        "matched_bin_share": float(len(period) / len(period_effort)) if len(period_effort) else None,
        "matched_dates": int(period["date"].nunique()),
        "matched_flight_records": int(period["flight_records"].sum()) if len(period) else 0,
        "matched_flight_counts_not_unique": float(period["flight_birds_in_transect"].sum()) if len(period) else 0,
        "all_matched_bins_correlation": corr_summary(period) if len(period) else {},
        "date-cluster_bootstrap_95_CI": cluster_bootstrap_ci(period) if len(period) else {},
        "daily_means_correlation": corr_summary(period.groupby("date", as_index=False).agg(
            bird_count_per_km2_surveyed=("bird_count_per_km2_surveyed", "mean"), integrated_density_birds_km2=("integrated_density_birds_km2", "mean"))) if len(period) else {},
    }
summary["data_window_by_year"] = {}
for year in range(2014, 2024):
    e = esas[esas["date"].astype(str).str.startswith(str(year))]
    m = matched[matched["date"].astype(str).str.startswith(str(year))]
    summary["data_window_by_year"][str(year)] = {
        "survey_bins": int(len(e)), "matched_bins": int(len(m)),
        "matched_dates": int(m["date"].nunique()),
        "matched_flight_counts_not_unique": float(m["flight_birds_in_transect"].sum()) if len(m) else 0,
    }
(OUT / "ESAS_BEJAB_VPTS_match_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
