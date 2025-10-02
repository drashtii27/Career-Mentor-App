# src/make_labels.py
import os, json, pathlib, re
import pandas as pd
import sqlalchemy as sa

PG_URL = os.getenv("PG_URL", "postgresql+psycopg2://career:career@localhost:5433/careerdb")
OUT_DIR = pathlib.Path("data/gold")
OUT_DIR.mkdir(parents=True, exist_ok=True)

engine = sa.create_engine(PG_URL)

def read_sql_dbapi(sql: str, params=None) -> pd.DataFrame:
    """Use DBAPI connection so pandas has a real .cursor()."""
    conn = engine.raw_connection()          # <-- DBAPI (psycopg2) connection
    try:
        cur = conn.cursor()
        cur.execute(sql, params or {})
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        df = pd.DataFrame(rows, columns=cols)
        return df
    finally:
        try:
            cur.close()
        except Exception:
            pass
        conn.close()

# ----------------------------
# 1) Auto-label for M3: is_data_role
# ----------------------------
def build_m3_labels():
    df = read_sql_dbapi("select job_id, title from jobs;")
    pat = re.compile(r"(data|analytics|machine learning|ml|ai|scientist|engineer)", re.I)
    df["is_data_role"] = df["title"].fillna("").apply(lambda t: int(bool(pat.search(t))))
    out = df[["job_id", "is_data_role"]].astype({"job_id": str, "is_data_role": int})
    out_path = OUT_DIR / "labels_role.csv"
    out.to_csv(out_path, index=False)
    print(f"[M3] wrote {out_path}  (rows={len(out)})")

# ----------------------------
# 2) Auto “truth” for M4 recommender
# ----------------------------
def build_m4_truth():
    profiles = {
        "Drashti": ["python", "sql", "spark", "machine learning", "seo", "ga4"],
        "Divya":   ["python", "pandas", "etl", "airflow", "postgres"],
        "Suyog":   ["git", "docker", "kubernetes", "mlops"],
        "Nikhil":  ["nlp", "spacy", "llm", "rag", "vector search"]
    }
    (OUT_DIR / "user_profiles.json").write_text(json.dumps(profiles, indent=2))

    jobs   = read_sql_dbapi("select job_id, title from jobs;")
    skills = read_sql_dbapi("select job_id, skill from job_skills;")

    jobs["job_id"]   = jobs["job_id"].astype(str)
    skills["job_id"] = skills["job_id"].astype(str)
    skills["skill"]  = skills["skill"].fillna("").str.lower()

    job2skills = skills.groupby("job_id")["skill"].apply(lambda s: set(x for x in s if x)).to_dict()

    rows = []
    for uid, skillset in profiles.items():
        prof = {s.lower() for s in skillset}
        for j in jobs["job_id"]:
            relevant = int(len(prof.intersection(job2skills.get(j, set()))) > 0)
            rows.append({"user_id": uid, "job_id": j, "relevant": relevant})

    out = pd.DataFrame(rows)
    out_path = OUT_DIR / "reco_truth.csv"
    out.to_csv(out_path, index=False)
    print(f"[M4] wrote {out_path} (rows={len(out)})")

if __name__ == "__main__":
    build_m3_labels()
    build_m4_truth()
    print("✅ labels ready in data/gold/")
