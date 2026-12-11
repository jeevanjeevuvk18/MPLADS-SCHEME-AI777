from pathlib import Path
import pandas as pd
import streamlit as st

ROOT = Path(__file__).parent

def csv_path(word):
    """Find the CSV anywhere in the repository, whatever folder it was uploaded to."""
    for f in sorted(ROOT.rglob("*.csv")):
        if word in f.name.lower():
            return f
    st.error(f"Cannot find the '{word}' CSV. Upload the data folder (mplads_recommended.csv, "
             "mplads_sanctioned.csv, mplads_completed.csv) to your GitHub repository.")
    st.stop()
K = "WORK_RECOMMENDATION_DTL_ID"
MONEY = ["recommended_amount", "sanctioned_amount", "released_amount", "utilised_amount", "actual_cost"]
DATES = ["recommendation_date", "sanction_date", "expected_date", "completion_date"]
COLS = ["id", "name", "district", "category", "mp_name", "constituency", *MONEY, *DATES,
        "stage", "status", "progress", "officer_id", "latitude", "longitude",
        "contractor_id", "delay_reason", "financial_year"]

@st.cache_data
def from_csv():
    r, s, c = [pd.read_csv(csv_path(n)).set_index(K)
               for n in ("recommended", "sanctioned", "completed")]
    m = s.combine_first(r).combine_first(c)
    out = pd.DataFrame(index=m.index)
    names = {"name": "WORK_DESCRIPTION", "category": "WORK_CATEGORY", "mp_name": "MP_NAME",
             "constituency": "CONSTITUENCY", "recommended_amount": "RECOMMENDED_AMOUNT",
             "sanctioned_amount": "SANCTION_AMOUNT", "actual_cost": "ACTUAL_AMOUNT", "stage": "WORK_STAGE"}
    for new, old in names.items():
        out[new] = m[old]
    out["name"] = out["name"].fillna("(no description)")
    out["district"] = m["IDA_NAME"].str.split("(").str[0].str.strip().str.title()
    for new, old in [("recommendation_date", "RECOMMENDATION_DATE"), ("sanction_date", "SANCTION_DATE"),
                     ("completion_date", "ACTUAL_END_DATE")]:
        out[new] = pd.to_datetime(m[old], format="%d-%b-%Y", errors="coerce")
    out["sanctioned_amount"] = s["SANCTION_AMOUNT"].reindex(m.index)
    out["status"] = "Proposed"
    out.loc[out.index.isin(s.index), "status"] = "Approved"
    out.loc[out.index.isin(s.index) & out.stage.isin(["Work partially Completed", "Physical Inspection"]), "status"] = "Ongoing"
    out.loc[out.index.isin(c.index) | (out.stage == "Work Completed"), "status"] = "Completed"
    out = out.rename_axis("id").reset_index()
    out["id"] = out["id"].astype(int)
    return out.reindex(columns=COLS)

def clean(df):
    df = df.reindex(columns=COLS)
    for col in MONEY + ["progress", "latitude", "longitude"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in DATES:
        df[col] = pd.to_datetime(df[col], errors="coerce")
    return df

def projects(db):
    """Supabase rows; falls back to the CSV files (read-only)."""
    if db:
        try:
            rows, start = [], 0
            while True:
                page = db.table("projects").select("*").order("id").range(start, start + 999).execute().data
                rows += page
                if len(page) < 1000:
                    break
                start += 1000
            if rows:
                return clean(pd.DataFrame(rows)), "Supabase"
        except Exception as e:
            st.error(f"Database error: {e}")
    return clean(from_csv()), "CSV files (not yet imported)"

def import_csv(db):
    df = from_csv().drop(columns=["officer_id", "progress", "released_amount", "utilised_amount", "expected_date"])
    for col in ["recommendation_date", "sanction_date", "completion_date"]:
        df[col] = df[col].dt.strftime("%Y-%m-%d")
    rows = df.astype(object).where(df.notna(), None).to_dict("records")
    for i in range(0, len(rows), 500):
        db.table("projects").upsert(rows[i:i + 500], ignore_duplicates=True).execute()
    return len(rows)
