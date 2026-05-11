import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import pandas as pd
import requests


@dataclass
class AdmieDataset:
    name: str
    remote_dir: str
    file_pattern: str
    local_dir: str
    parser: str


DATASETS = {
    # Confirmed pattern already used in repo
    "ape_production": AdmieDataset(
        name="ape_production",
        remote_dir="type-file",
        file_pattern="{ymd}_RealTimeSCADARES_01.xls",
        local_dir="APE Production/admie_paragogi_ape_2025",
        parser="scada_res_daily",
    ),
    # Existing historical files in repo show this naming family
    "unit_availability": AdmieDataset(
        name="unit_availability",
        remote_dir="isp-results",
        file_pattern="{ymd}_ISP1UnitAvailabilities_01.xlsx",
        local_dir="admie_unit_availability_2025/ISP1UnitAvailabilities",
        parser="unit_availability_xlsx",
    ),
}


def build_url(dataset: AdmieDataset, day: pd.Timestamp) -> str:
    y = day.strftime("%Y")
    m = day.strftime("%m")
    ymd = day.strftime("%Y%m%d")
    return (
        "https://www.admie.gr/sites/default/files/attached-files/"
        f"{dataset.remote_dir}/{y}/{m}/{dataset.file_pattern.format(ymd=ymd)}"
    )


def download_dataset(dataset: AdmieDataset, start: str, end: str, output_root: Path) -> Path:
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0"})

    outdir = output_root / dataset.local_dir
    outdir.mkdir(parents=True, exist_ok=True)

    for day in pd.date_range(start, end, freq="D"):
        url = build_url(dataset, day)
        fname = dataset.file_pattern.format(ymd=day.strftime("%Y%m%d"))
        target = outdir / fname
        try:
            r = session.get(url, timeout=60)
            if r.status_code == 200 and len(r.content) > 800:
                target.write_bytes(r.content)
                print(f"[{dataset.name}] saved {fname}")
            else:
                print(f"[{dataset.name}] missing {fname} ({r.status_code})")
        except Exception as e:
            print(f"[{dataset.name}] error {fname}: {e}")

    return outdir


def parse_scada_res_daily(input_dir: Path, output_csv: Path) -> None:
    rows = []
    for f in sorted(input_dir.glob("*.xls")):
        try:
            df = pd.read_excel(f, engine="xlrd")
            daily = df.iloc[[1]].copy()
            cols = ["date"] + [str(i) for i in range(1, 26)]
            daily.columns = cols
            rows.append(daily)
        except Exception as e:
            print(f"[ape_production] parse error {f.name}: {e}")

    if not rows:
        raise RuntimeError("No parsable SCADA RES files found")

    final_df = pd.concat(rows, ignore_index=True)
    final_df["date"] = pd.to_datetime(final_df["date"], format="%d-%m-%Y", errors="coerce")
    final_df = final_df.sort_values("date")
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    final_df.to_csv(output_csv, index=False)


def parse_unit_availability(input_dir: Path, output_csv: Path) -> None:
    rows = []
    for f in sorted(input_dir.glob("*.xlsx")):
        try:
            df = pd.read_excel(f)
            df["source_file"] = f.name
            rows.append(df)
        except Exception as e:
            print(f"[unit_availability] parse error {f.name}: {e}")

    if not rows:
        raise RuntimeError("No parsable unit availability files found")

    final_df = pd.concat(rows, ignore_index=True)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    final_df.to_csv(output_csv, index=False)


def run_parser(dataset: AdmieDataset, downloaded_dir: Path, output_root: Path) -> None:
    if dataset.parser == "scada_res_daily":
        parse_scada_res_daily(downloaded_dir, output_root / "APE Production/ape_prod_2025.csv")
    elif dataset.parser == "unit_availability_xlsx":
        parse_unit_availability(downloaded_dir, output_root / "admie_unit_availability_2025/unit_availability_2025.csv")
    else:
        raise ValueError(f"Unknown parser: {dataset.parser}")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="ADMIE backcasting pipeline runner")
    p.add_argument("--start", default="2025-01-01")
    p.add_argument("--end", default="2025-12-31")
    p.add_argument("--root", default=".", help="Project root for outputs")
    p.add_argument(
        "--datasets",
        nargs="+",
        default=["ape_production", "unit_availability"],
        choices=list(DATASETS.keys()),
    )
    p.add_argument("--skip-download", action="store_true")
    p.add_argument("--skip-parse", action="store_true")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    root = Path(args.root)

    for key in args.datasets:
        ds = DATASETS[key]
        target_dir = root / ds.local_dir
        if not args.skip_download:
            target_dir = download_dataset(ds, args.start, args.end, root)
        if not args.skip_parse:
            run_parser(ds, target_dir, root)
