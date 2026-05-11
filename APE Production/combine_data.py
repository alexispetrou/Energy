import pandas as pd
from pathlib import Path

folder = Path("APE Production/admie_paragogi_ape_2025")
files = sorted(folder.glob("*.xls"))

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

print(final_df.head())
print(final_df.shape)


final_df.to_csv("APE Production/ape_prod_2025.csv", index=False)