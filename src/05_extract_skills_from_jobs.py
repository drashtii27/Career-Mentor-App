import glob, pathlib, pandas as pd, re
import pyarrow.parquet as pq
from bs4 import BeautifulSoup

def load_skills():
    df = pd.read_csv("data/ref/skills.csv")
    return [s.strip().lower() for s in df["skill"].dropna().unique()]

def clean_html(raw_html: str) -> str:
    if not isinstance(raw_html, str):
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    text = soup.get_text(separator=" ")
    return re.sub(r"\s+", " ", text).strip().lower()

def main():
    if not glob.glob("data/silver/jobs/dt=*/"):
        raise SystemExit("Run 03_clean_jobs_spark.py first.")

    table = pq.read_table("data/silver/jobs")
    pdf = table.to_pandas()

    skills = load_skills()
    out_rows = []

    for _, r in pdf.iterrows():
        title = str(r.get("title", "")).lower()
        desc = clean_html(r.get("description", ""))
        text = f"{title} {desc}"

        found = [s for s in skills if s in text]  # substring match
        for s in set(found):
            out_rows.append({"job_id": r["job_id"], "skill": s})

    pathlib.Path("data/gold").mkdir(parents=True, exist_ok=True)
    pd.DataFrame(out_rows).to_csv("data/gold/job_skills.csv", index=False)
    print(f"Wrote {len(out_rows)} skill matches to data/gold/job_skills.csv")

if __name__ == "__main__":
    main()
