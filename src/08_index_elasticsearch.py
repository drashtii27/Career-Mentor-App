import os, pandas as pd, numpy as np
from elasticsearch import Elasticsearch
from dotenv import load_dotenv

load_dotenv()
es = Elasticsearch(os.getenv("ES_URL", "http://localhost:9200"))

def clean_doc(d):
    """Convert NaN/NaT to None so ES accepts it"""
    return {k: (None if pd.isna(v) else v) for k, v in d.items()}

def main():
    df = pd.read_parquet("data/silver/jobs")

    # recreate index
    es.indices.delete(index="jobs", ignore_unavailable=True)
    es.indices.create(index="jobs", ignore=400)

    docs = df[["job_id","title","company","location",
               "description","salary_mid","posted_ts","url"]].to_dict("records")

    from tqdm import tqdm
    for d in tqdm(docs):
        es.index(index="jobs", id=d["job_id"], document=clean_doc(d), refresh=False)

    es.indices.refresh(index="jobs")
    print(f"Indexed {len(docs)} jobs into Elasticsearch")

if __name__ == "__main__":
    main()
