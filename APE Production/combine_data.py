import argparse
from pathlib import Path

import pandas as pd


def combine_daily_files(input_dir: Path, output_csv: Path) -> None:
    files = sorted(input_dir.glob("*.xls"))
    if not files:
        raise FileNotFoundError(f"No .xls files found in: {input_dir}")

    dfs = []
    for file in files:
        try:
            df = pd.read_excel(file, engine="xlrd")

            df = df.iloc[[1]].copy()
            cols = ["date"] + [str(i) for i in range(1, 26)]
            df.columns = cols
            dfs.append(df)
            print(f"Loaded: {file.name}")
        except Exception as e:
            print(f"Error with {file.name}: {e}")

    final_df = pd.concat(dfs, ignore_index=True)
    final_df["date"] = pd.to_datetime(final_df["date"], format="%d-%m-%Y", errors="coerce")
    final_df = final_df.sort_values("date")

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    final_df.to_csv(output_csv, index=False)
    print(f"Saved combined dataset: {output_csv}")
    print(final_df.head())
    print(final_df.shape)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Combine ADΜΗΕ daily xls files into one CSV file."
    )
    parser.add_argument(
        "--input-dir",
        default="APE Production/admie_paragogi_ape_2025",
        help="Directory containing daily .xls files",
    )
    parser.add_argument(
        "--output-csv",
        default="APE Production/ape_prod_2025.csv",
        help="Output CSV file path",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    combine_daily_files(Path(args.input_dir), Path(args.output_csv))
