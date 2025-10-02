import os
import pandas as pd
import numpy as np
import pyarrow.parquet as pq
from sqlalchemy import create_engine, text
from psycopg2.extras import execute_values
from dotenv import load_dotenv

# --- Load env + DB engine
load_dotenv()
PG_URL = os.getenv("PG_URL")
assert PG_URL, "Set PG_URL in .env (e.g. postgresql+psycopg2://career:career@localhost:5432/careerdb)"
engine = create_engine(PG_URL)

# --- Helpers
def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize pandas DF so psycopg2 can insert it."""
    df = df.replace({pd.NA: None, np.nan: None})
    for c in df.columns:
        if pd.api.types.is_string_dtype(df[c]):
            df[c] = df[c].astype(object)
    if "posted_ts" in df.columns:
        df["posted_ts"] = pd.to_datetime(df["posted_ts"], errors="coerce", utc=True)
        df["posted_ts"] = df["posted_ts"].dt.tz_localize(None)
    if "dt" in df.columns:
        df["dt"] = pd.to_datetime(df["dt"], errors="coerce").dt.date
    return df

def bulk_insert(table_name: str, cols: list[str], values: list[tuple]):
    raw = engine.raw_connection()
    try:
        with raw.cursor() as cur:
            sql = f"insert into {table_name} ({', '.join(cols)}) values %s"
            execute_values(cur, sql, values, page_size=1000)
        raw.commit()
    finally:
        raw.close()

# --- Ensure final tables exist
def ensure_tables():
    with engine.begin() as con:
        con.execute(text("""
        create table if not exists jobs (
            job_id text primary key,
            title text,
            company text,
            location text,
            lat double precision,
            lon double precision,
            description text,
            category text,
            salary_min double precision,
            salary_max double precision,
            salary_mid double precision,
            posted_raw text,
            posted_ts timestamp,
            dt date,
            url text
        );
        """))
        con.execute(text("""
        create table if not exists job_skills (
            job_id text,
            skill  text,
            primary key (job_id, skill)
        );
        """))

# --- Load jobs
def load_jobs():
    table = pq.read_table("data/silver/jobs")
    df = clean_dataframe(table.to_pandas())

    # Deduplicate jobs by latest posted_ts
    df = df.sort_values("posted_ts", ascending=False).drop_duplicates(subset=["job_id"], keep="first")

    cols = [
        "job_id","title","company","location","lat","lon","description","category",
        "salary_min","salary_max","salary_mid","posted_raw","posted_ts","dt","url"
    ]
    values = list(df[cols].itertuples(index=False, name=None))

    # staging
    with engine.begin() as con:
        con.execute(text("drop table if exists jobs_stage"))
        con.execute(text("""
            create table jobs_stage (
                job_id text,
                title text,
                company text,
                location text,
                lat double precision,
                lon double precision,
                description text,
                category text,
                salary_min double precision,
                salary_max double precision,
                salary_mid double precision,
                posted_raw text,
                posted_ts timestamp,
                dt date,
                url text
            );
        """))

    bulk_insert("jobs_stage", cols, values)

    # upsert
    with engine.begin() as con:
        con.execute(text("""
            insert into jobs as t
            (job_id, title, company, location, lat, lon, description, category,
             salary_min, salary_max, salary_mid, posted_raw, posted_ts, dt, url)
            select distinct on (job_id)
                   job_id, title, company, location, lat, lon, description, category,
                   salary_min, salary_max, salary_mid, posted_raw, posted_ts, dt, url
            from jobs_stage
            order by job_id, posted_ts desc nulls last
            on conflict (job_id) do update set
                title       = excluded.title,
                company     = excluded.company,
                location    = excluded.location,
                lat         = excluded.lat,
                lon         = excluded.lon,
                description = excluded.description,
                category    = excluded.category,
                salary_min  = excluded.salary_min,
                salary_max  = excluded.salary_max,
                salary_mid  = excluded.salary_mid,
                posted_raw  = excluded.posted_raw,
                posted_ts   = excluded.posted_ts,
                dt          = excluded.dt,
                url         = excluded.url;
            drop table jobs_stage;
        """))

    print(f"Loaded {len(values)} unique jobs into Postgres.")

# --- Load job skills
def load_job_skills():
    df = pd.read_csv("data/gold/job_skills.csv").astype({"job_id": str, "skill": str})
    df = clean_dataframe(df)
    df = df.drop_duplicates(subset=["job_id", "skill"], keep="first")

    cols = ["job_id","skill"]
    values = list(df[cols].itertuples(index=False, name=None))

    # staging
    with engine.begin() as con:
        con.execute(text("drop table if exists job_skills_stage"))
        con.execute(text("""
            create table job_skills_stage (
                job_id text,
                skill  text
            );
        """))

    bulk_insert("job_skills_stage", cols, values)

    # upsert
    with engine.begin() as con:
        con.execute(text("""
            insert into job_skills as t (job_id, skill)
            select job_id, skill from job_skills_stage
            on conflict (job_id, skill) do nothing;
            drop table job_skills_stage;
        """))

    print(f"Loaded {len(values)} unique job-skill pairs into Postgres.")

# --- Main
def main():
    ensure_tables()
    load_jobs()
    load_job_skills()

if __name__ == "__main__":
    main()
