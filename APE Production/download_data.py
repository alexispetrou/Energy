import argparse
from pathlib import Path

import pandas as pd
import requests


def download_admie_ape(start_date: str, end_date: str, output_dir: Path) -> None:
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0"})

    output_dir.mkdir(parents=True, exist_ok=True)
    dates = pd.date_range(start_date, end_date, freq="D")

    print(f"Downloading {len(dates)} files into: {output_dir}")
    for d in dates:
        y = d.strftime("%Y")
        m = d.strftime("%m")
        ymd = d.strftime("%Y%m%d")

        url = (
            "https://www.admie.gr/sites/default/files/attached-files/type-file/"
            f"{y}/{m}/{ymd}_RealTimeSCADARES_01.xls"
        )
        outpath = output_dir / f"{ymd}_RealTimeSCADARES_01.xls"

        try:
            r = session.get(url, timeout=60)
            if r.status_code == 200 and len(r.content) > 1000:
                outpath.write_bytes(r.content)
                print("Saved:", outpath.name)
            else:
                print("Missing:", outpath.name, r.status_code)
        except Exception as e:
            print("Error:", outpath.name, e)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download ADΜΗΕ RealTime SCADA RES xls files for a date range."
    )
    parser.add_argument("--start", default="2025-01-01", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", default="2025-12-31", help="End date (YYYY-MM-DD)")
    parser.add_argument(
        "--output-dir",
        default="APE Production/admie_paragogi_ape_2025",
        help="Directory where .xls files will be saved",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    download_admie_ape(args.start, args.end, Path(args.output_dir))
