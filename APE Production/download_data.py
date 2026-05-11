import requests
import pandas as pd
from pathlib import Path

session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0"})

outdir = Path("admie_paragogi_ape_2025")
outdir.mkdir(exist_ok=True)

dates = pd.date_range("2025-01-01", "2025-12-31", freq="D")

for d in dates:
    
    
    y = d.strftime("%Y")
    m = d.strftime("%m")
    ymd = d.strftime("%Y%m%d")

    url = f"https://www.admie.gr/sites/default/files/attached-files/type-file/{y}/{m}/{ymd}_RealTimeSCADARES_01.xls"
    outpath = outdir / f"{ymd}_RealTimeSCADARES_01.xls"

    try:
        r = session.get(url, timeout=60)
        if r.status_code == 200 and len(r.content) > 1000:
            outpath.write_bytes(r.content)
            print("Saved:", outpath.name)
        else:
            print("Missing:", outpath.name, r.status_code)
    except Exception as e:
        print("Error:", outpath.name, e)