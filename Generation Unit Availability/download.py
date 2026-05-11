import requests
from pathlib import Path

base_dir = Path("admie_unit_availability_2025")
base_dir.mkdir(exist_ok=True)

filetype = "ISP1UnitAvailabilities"

api_url = (
    "https://www.admie.gr/getOperationMarketFilewRange"
    f"?dateStart=2025-01-01&dateEnd=2025-12-31&FileCategory={filetype}"
)

r = requests.get(api_url, timeout=60)
r.raise_for_status()
items = r.json()

print(f"Found {len(items)} files")

outdir = base_dir / filetype
outdir.mkdir(exist_ok=True)

for item in items:
    file_url = item.get("url") or item.get("URL") or item.get("fileUrl") or item.get("file_path")
    if not file_url:
        print("Skip item without URL:", item)
        continue

    filename = file_url.split("/")[-1].split("?")[0]
    outpath = outdir / filename

    if outpath.exists():
        print("Skip existing:", filename)
        continue

    rf = requests.get(file_url, timeout=120)
    rf.raise_for_status()
    outpath.write_bytes(rf.content)
    print("Saved:", filename)