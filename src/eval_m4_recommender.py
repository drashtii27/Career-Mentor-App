# eval_m4_recommender.py
import pandas as pd, numpy as np, json, time
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

jobs = pd.read_parquet("data/silver/jobs")[["job_id","title","description"]].astype({"job_id":str})
jobs["text"] = (jobs["title"].fillna("")+" "+jobs["description"].fillna("")).str.lower()

tfidf = TfidfVectorizer(max_features=100000, stop_words="english")
X = tfidf.fit_transform(jobs["text"])

truth = pd.read_csv("data/gold/reco_truth.csv").astype({"job_id":str})
profiles = json.load(open("data/gold/user_profiles.json"))

def score_profile(skills):
    q = " ".join(skills).lower()
    qv = tfidf.transform([q])
    sims = cosine_similarity(qv, X).ravel()
    idx = np.argsort(-sims)[:50]
    return jobs.iloc[idx][["job_id"]].assign(score=sims[idx])

def recall_ndcg_at_k(rels, ranked_ids, K=10):
    rel_at_k = [rels.get(j,0) for j in ranked_ids[:K]]
    recall = sum(rel_at_k)/max(1,sum(rels.values()))
    gains = [(2**r-1)/np.log2(i+2) for i,r in enumerate(rel_at_k)]
    ideal = sorted(rels.values(), reverse=True)[:K]
    ideal_gains = [(2**r-1)/np.log2(i+2) for i,r in enumerate(ideal)]
    ndcg = (sum(gains)/max(1e-9,sum(ideal_gains))) if ideal_gains else 0.0
    return recall, ndcg

recs = []
R, N = [], []   
lat = []

for u, skills in profiles.items():
    t0 = time.perf_counter()
    rec = score_profile(skills)
    lat.append(time.perf_counter() - t0)

    rels = truth[truth["user_id"] == u].set_index("job_id")["relevant"].to_dict()
    ranked = rec["job_id"].tolist()
    r, n = recall_ndcg_at_k(rels, ranked, K=10)
    R.append(r)
    N.append(n)

print(json.dumps({
  "M4_recall@10": float(np.mean(R)),
  "M4_ndcg@10": float(np.mean(N)),
  "M4_p95_ms": float(np.percentile(lat, 95) * 1000)
}, indent=2))

