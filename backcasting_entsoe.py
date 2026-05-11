import argparse
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union

import pandas as pd
from entsoe import EntsoePandasClient


@dataclass
class DatasetJob:
    name: str
    file_name: str
    area_code: str = "GR"
    border_from: Optional[str] = None
    border_to: Optional[str] = None


BIDDING_ZONES = {
    "GR": "10YGR-HTSO-----Y",
    "IT": "10YIT-GRTN-----B",
    "AL": "10YAL-KESH-----5",
    "MK": "10YMK-MEPSO----8",
    "BG": "10YCA-BULGARIA-R",
    "TR": "10YTR-TEIAS----W",
    "UK": "10Y1001A1001A92E",
    "NO": "10YNO-0--------C",
    "CH": "10YCH-SWISSGRIDZ",
}


def normalize_series(data: Union[pd.Series, pd.DataFrame], dataset: str, source: str, zone: str) -> pd.DataFrame:
    if isinstance(data, pd.Series):
        df = data.reset_index()
        df.columns = ["datetime_utc", "value"]
    else:
        df = data.reset_index()
        time_col = df.columns[0]
        value_cols = [c for c in df.columns if c != time_col]
        if len(value_cols) == 1:
            df = df[[time_col, value_cols[0]]]
            df.columns = ["datetime_utc", "value"]
        else:
            df = df.melt(id_vars=[time_col], value_vars=value_cols, var_name="metric", value_name="value")
            df = df.rename(columns={time_col: "datetime_utc"})
            df["dataset"] = dataset + ":" + df["metric"].astype(str)
            df["source"] = source
            df["bidding_zone"] = zone
            return df[["datetime_utc", "dataset", "bidding_zone", "value", "source"]]

    df["dataset"] = dataset
    df["source"] = source
    df["bidding_zone"] = zone
    return df[["datetime_utc", "dataset", "bidding_zone", "value", "source"]]


def run_jobs(client: EntsoePandasClient, jobs: list[DatasetJob], start: pd.Timestamp, end: pd.Timestamp, outdir: Path):
    outdir.mkdir(parents=True, exist_ok=True)

    for job in jobs:
        zone = BIDDING_ZONES[job.area_code]
        print(f"Running: {job.name}")

        if job.name == "load_forecast":
            s = client.query_load_forecast(zone, start=start, end=end)
            df = normalize_series(s.squeeze() if isinstance(s, pd.DataFrame) else s, job.name, "ENTSO-E", job.area_code)
        elif job.name == "renewable_forecast":
            s = client.query_wind_and_solar_forecast(zone, start=start, end=end)
            if isinstance(s, pd.DataFrame):
                s = s.sum(axis=1)
            df = normalize_series(s, job.name, "ENTSO-E", job.area_code)
        elif job.name == "day_ahead_prices":
            s = client.query_day_ahead_prices(zone, start=start, end=end)
            df = normalize_series(s, job.name, "ENTSO-E", job.area_code)
        elif job.name == "hydro_inflows":
            s = client.query_aggregate_water_reservoirs_and_hydro_storage(zone, start=start, end=end)
            df = normalize_series(s, job.name, "ENTSO-E", job.area_code)
        elif job.name == "unit_availability":
            s = client.query_unavailability_of_generation_units(zone, start=start, end=end)
            if not isinstance(s, pd.DataFrame):
                s = pd.DataFrame(s)
            if s.empty:
                print("No rows returned for unit availability")
                continue
            s = s.copy()
            if "start" in s.columns:
                s = s.rename(columns={"start": "datetime_utc"})
            elif "event_start" in s.columns:
                s = s.rename(columns={"event_start": "datetime_utc"})
            else:
                s["datetime_utc"] = pd.NaT
            s["dataset"] = job.name
            s["source"] = "ENTSO-E"
            s["bidding_zone"] = job.area_code
            if "actual_availability" in s.columns:
                s["value"] = s["actual_availability"]
            elif "nominal_power" in s.columns:
                s["value"] = s["nominal_power"]
            else:
                s["value"] = pd.NA
            df = s[["datetime_utc", "dataset", "bidding_zone", "value", "source"]]
        elif job.name == "cross_border_flows":
            from_zone = BIDDING_ZONES[job.border_from]
            to_zone = BIDDING_ZONES[job.border_to]
            s = client.query_crossborder_flows(from_zone, to_zone, start=start, end=end)
            df = normalize_series(s, job.name, "ENTSO-E", f"{job.border_from}-{job.border_to}")
        else:
            print(f"Skip unsupported job: {job.name}")
            continue

        out_file = outdir / job.file_name
        df.to_csv(out_file, index=False)
        print(f"Saved: {out_file}")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Back-casting data collector from ENTSO-E API.")
    p.add_argument("--start", default="2025-01-01", help="UTC start date YYYY-MM-DD")
    p.add_argument("--end", default="2026-01-01", help="UTC end date YYYY-MM-DD (exclusive)")
    p.add_argument("--outdir", default="outputs/2025_backcasting", help="Output folder")
    p.add_argument("--token", default=None, help="ENTSO-E API token (or env ENTSOE_API_TOKEN)")
    p.add_argument("--eu-plus", action="store_true", help="Run EU+ sample (GR, IT, BG, UK, NO, CH)")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    token = args.token or os.getenv("ENTSOE_API_TOKEN")
    if not token:
        raise ValueError("Set ENTSOE_API_TOKEN env var or pass --token")

    client = EntsoePandasClient(api_key=token)
    start = pd.Timestamp(args.start, tz="UTC")
    end = pd.Timestamp(args.end, tz="UTC")

    jobs = [
        DatasetJob("load_forecast", "gr_load_forecast.csv", area_code="GR"),
        DatasetJob("renewable_forecast", "gr_res_forecast.csv", area_code="GR"),
        DatasetJob("day_ahead_prices", "gr_day_ahead_prices.csv", area_code="GR"),
        DatasetJob("hydro_inflows", "gr_hydro_inflows.csv", area_code="GR"),
        DatasetJob("unit_availability", "gr_unit_availability.csv", area_code="GR"),
        DatasetJob("cross_border_flows", "flow_it_gr.csv", border_from="IT", border_to="GR"),
        DatasetJob("cross_border_flows", "flow_al_gr.csv", border_from="AL", border_to="GR"),
        DatasetJob("cross_border_flows", "flow_mk_gr.csv", border_from="MK", border_to="GR"),
        DatasetJob("cross_border_flows", "flow_bg_gr.csv", border_from="BG", border_to="GR"),
        DatasetJob("cross_border_flows", "flow_tr_gr.csv", border_from="TR", border_to="GR"),
    ]

    if args.eu_plus:
        for c in ["IT", "BG", "UK", "NO", "CH"]:
            jobs.append(DatasetJob("day_ahead_prices", f"{c.lower()}_day_ahead_prices.csv", area_code=c))

    run_jobs(client, jobs, start, end, Path(args.outdir))
