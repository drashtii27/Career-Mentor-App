import pandas as pd, pathlib
from rapidfuzz.process import extractOne

def main():
    jobs = pd.read_parquet("data/silver/jobs")  # reads partitioned
    bls_path = "data/ref/bls_wages.csv"
    if not pathlib.Path(bls_path).exists():
        print("Note: data/ref/bls_wages.csv not found. Skipping join.")
        jobs.to_parquet("data/gold/jobs_enriched.parquet", index=False)
        return

    bls  = pd.read_csv(bls_path)  # expected: soc_code, occupation, median_wage
    occs = bls["occupation"].fillna("").tolist()

    def match_occ(title):
        if not isinstance(title,str) or not title: return None
        m = extractOne(title, occs, score_cutoff=80)
        return m[0] if m else None

    jobs["occupation_match"] = jobs["title"].apply(match_occ)
    out = jobs.merge(bls, left_on="occupation_match", right_on="occupation", how="left")
    pathlib.Path("data/gold").mkdir(parents=True, exist_ok=True)
    out.to_parquet("data/gold/jobs_enriched.parquet", index=False)
    print("Wrote data/gold/jobs_enriched.parquet")

if __name__ == "__main__":
    main()
