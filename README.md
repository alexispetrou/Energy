# Energy Back-casting (2025)

Αυτό το repository περιέχει βάση για το **Task 1 (Back-casting 2025)** και μπορεί να επεκταθεί για το **Task 2 (EU+)**.

## Τι κάνει ήδη
- Κατεβάζει ημερήσια αρχεία ADΜΗΕ για παραγωγή ΑΠΕ (SCADA RES).
- Ενοποιεί τα ημερήσια `.xls` σε ένα ενιαίο `.csv`.

## Γρήγορη εκτέλεση

### 1) Εγκατάσταση εξαρτήσεων
```bash
python -m venv .venv
source .venv/bin/activate
pip install pandas requests xlrd
```

### 2) Λήψη δεδομένων ΑΠΕ για 2025
```bash
python "APE Production/download_data.py" --start 2025-01-01 --end 2025-12-31
```

### 3) Ενοποίηση αρχείων
```bash
python "APE Production/combine_data.py"
```

Τελικό αρχείο: `APE Production/ape_prod_2025.csv`

---

## Προτεινόμενη δομή για τα υπόλοιπα datasets (Task 1)
Για να καλυφθούν πλήρως τα ζητούμενα:
- Ζήτηση (πρόβλεψη)
- Παραγωγή ΑΠΕ (πρόβλεψη)
- Εισροές υδάτων
- Διαθεσιμότητα μονάδων
- Τιμές Day-Ahead
- Διασυνοριακές ροές (IT-GR, AL-GR, MK-GR, BG-GR, TR-GR)

προτείνεται να δημιουργηθούν επιπλέον scripts με κοινό pattern:
- `download_<dataset>.py`
- `transform_<dataset>.py`
- κοινό schema: `datetime_utc`, `bidding_zone`, `value`, `source`

## Task 2 (EU+) επέκταση
- Παραμετροποίηση χώρας/ζώνης (π.χ. `GR`, `IT`, `BG`, `RS`, `TR`, `UK`, `NO`, `CH`)
- Ενοποίηση σε κοινό format για εύκολη εισαγωγή στο market model
- Logging ελλιπών ημερομηνιών και data-quality checks


## Πλήρης κάλυψη εκφώνησης (ENTSO-E API)
Χρησιμοποίησε το νέο script `backcasting_entsoe.py` για:
- Ζήτηση (forecast)
- ΑΠΕ forecast
- Day-ahead τιμές
- Διασυνοριακές ροές IT/AL/MK/BG/TR με GR

```bash
pip install entsoe-py pandas
export ENTSOE_API_TOKEN=\"<YOUR_TOKEN>\"
python backcasting_entsoe.py --start 2025-01-01 --end 2026-01-01
```

Για επέκταση EU+:
```bash
python backcasting_entsoe.py --start 2025-01-01 --end 2026-01-01 --eu-plus
```

Το script καλύπτει πλέον και:
- `hydro_inflows` (εισροές/αποθέματα υδρο)
- `unit_availability` (διαθεσιμότητα μονάδων)

Outputs παράγονται στο ίδιο schema (`datetime_utc,dataset,bidding_zone,value,source`).


## ADMIE full pipeline
Για να τρέξεις **ό,τι υπάρχει από ADMIE στο repo** (ΑΠΕ παραγωγή + διαθεσιμότητα μονάδων):

```bash
pip install pandas requests xlrd openpyxl
python admie_backcasting.py --start 2025-01-01 --end 2025-12-31
```

Παράγει:
- `APE Production/ape_prod_2025.csv`
- `admie_unit_availability_2025/unit_availability_2025.csv`

Αν έχεις ήδη κατεβασμένα αρχεία:
```bash
python admie_backcasting.py --skip-download
```


## Task 1 - πλήρης λίστα ζητούμενων
Για να παραχθούν **όλα** τα ζητούμενα της εκφώνησης σε ένα run (με primary source ENTSO-E TP):

```bash
pip install entsoe-py pandas
export ENTSOE_API_TOKEN="<YOUR_TOKEN>"
python task1_backcasting_pipeline.py --start 2025-01-01 --end 2026-01-01
```

Παράγονται:
- `load_forecast.csv`
- `res_forecast.csv`
- `hydro_inflows.csv`
- `unit_availability.csv` (όταν επιστρέφεται από endpoint)
- `day_ahead_prices.csv`
- `flow_it_gr.csv`, `flow_al_gr.csv`, `flow_mk_gr.csv`, `flow_bg_gr.csv`, `flow_tr_gr.csv`
