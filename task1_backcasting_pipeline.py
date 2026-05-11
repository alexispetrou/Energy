import argparse
import os
from pathlib import Path

import pandas as pd
from entsoe import EntsoePandasClient

BIDDING_ZONES = {
    "GR": "10YGR-HTSO-----Y",
    "IT": "10YIT-GRTN-----B",
    "AL": "10YAL-KESH-----5",
    "MK": "10YMK-MEPSO----8",
    "BG": "10YCA-BULGARIA-R",
    "TR": "10YTR-TEIAS----W",
}


def to_tidy(data, dataset, zone):
    if isinstance(data, pd.Series):
        df = data.reset_index()
        df.columns = ["datetime_utc", "value"]
        df["dataset"] = dataset
    else:
        df = data.reset_index()
        tcol = df.columns[0]
        val_cols = [c for c in df.columns if c != tcol]
        if len(val_cols) == 1:
            df = df[[tcol, val_cols[0]]].rename(columns={tcol: "datetime_utc", val_cols[0]: "value"})
            df["dataset"] = dataset
        else:
            df = df.melt(id_vars=[tcol], value_vars=val_cols, var_name="metric", value_name="value")
            df = df.rename(columns={tcol: "datetime_utc"})
            df["dataset"] = dataset + ":" + df["metric"].astype(str)
    df["bidding_zone"] = zone
    df["source"] = "ENTSO-E"
    return df[["datetime_utc", "dataset", "bidding_zone", "value", "source"]]


def run(token: str, start: str, end: str, outdir: Path) -> None:
    client = EntsoePandasClient(api_key=token)
    s = pd.Timestamp(start, tz="UTC")
    e = pd.Timestamp(end, tz="UTC")
    gr = BIDDING_ZONES["GR"]

    outdir.mkdir(parents=True, exist_ok=True)

    datasets = {
        "load_forecast": to_tidy(client.query_load_forecast(gr, start=s, end=e), "load_forecast", "GR"),
        "res_forecast": to_tidy(client.query_wind_and_solar_forecast(gr, start=s, end=e), "res_forecast", "GR"),
        "hydro_inflows": to_tidy(client.query_aggregate_water_reservoirs_and_hydro_storage(gr, start=s, end=e), "hydro_inflows", "GR"),
        "day_ahead_prices": to_tidy(client.query_day_ahead_prices(gr, start=s, end=e), "day_ahead_prices", "GR"),
    }

    try:
        ua = client.query_unavailability_of_generation_units(gr, start=s, end=e)
        if not isinstance(ua, pd.DataFrame):
            ua = pd.DataFrame(ua)
        if not ua.empty:
            if "start" in ua.columns:
                ua = ua.rename(columns={"start": "datetime_utc"})
            ua["dataset"] = "unit_availability"
            ua["bidding_zone"] = "GR"
            ua["source"] = "ENTSO-E"
            ua["value"] = ua.get("actual_availability", ua.get("nominal_power", pd.NA))
            datasets["unit_availability"] = ua[["datetime_utc", "dataset", "bidding_zone", "value", "source"]]
    except Exception as ex:
        print(f"unit_availability warning: {ex}")

    for pair in [("IT", "GR"), ("AL", "GR"), ("MK", "GR"), ("BG", "GR"), ("TR", "GR")]:
        frm, to = pair
        key = f"flow_{frm.lower()}_{to.lower()}"
        flow = client.query_crossborder_flows(BIDDING_ZONES[frm], BIDDING_ZONES[to], start=s, end=e)
        datasets[key] = to_tidy(flow, "cross_border_flows", f"{frm}-{to}")

    for name, df in datasets.items():
        df.to_csv(outdir / f"{name}.csv", index=False)
        print("saved", name)


def parse_args():
    p = argparse.ArgumentParser(description="Task1 full backcasting pipeline (ENTSO-E primary source)")
    p.add_argument("--start", default="2025-01-01")
    p.add_argument("--end", default="2026-01-01")
    p.add_argument("--outdir", default="outputs/task1_2025")
    p.add_argument("--token", default=None)
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    token = args.token or os.getenv("ENTSOE_API_TOKEN")
    if not token:
        raise ValueError("Missing ENTSOE API token")
    run(token, args.start, args.end, Path(args.outdir))
