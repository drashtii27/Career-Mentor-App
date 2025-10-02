# eval_m3_classifier.py
import pandas as pd, numpy as np, time, json
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, confusion_matrix

jobs = pd.read_parquet("data/silver/jobs")[["job_id","title","description"]].astype({"job_id":str})
gold = pd.read_csv("data/gold/labels_role.csv").astype({"job_id":str})
df = gold.merge(jobs, on="job_id", how="inner")
X_txt = (df["title"].fillna("") + " " + df["description"].fillna("")).values
y = df["is_data_role"].astype(int).values

Xtr, Xte, ytr, yte = train_test_split(X_txt, y, test_size=0.3, random_state=42, stratify=y)
tfidf = TfidfVectorizer(max_features=50000, ngram_range=(1,2))
Xtrv = tfidf.fit_transform(Xtr); Xtev = tfidf.transform(Xte)

clf = LogisticRegression(max_iter=1000, n_jobs=1)
clf.fit(Xtrv, ytr)

# latency over single-row predictions
import timeit
def predict_one(i): clf.predict_proba(Xtev[i])
lat = timeit.repeat(lambda: predict_one(0), repeat=100, number=1)
p95 = np.percentile(lat,95)*1000

proba = clf.predict_proba(Xtev)[:,1]
auc = roc_auc_score(yte, proba)
ap  = average_precision_score(yte, proba)

pred = (proba>=0.5).astype(int)
tn, fp, fn, tp = confusion_matrix(yte, pred).ravel()

print(json.dumps({
  "M3_auc": float(auc), "M3_pr_auc": float(ap),
  "M3_confusion": {"tp":int(tp),"fp":int(fp),"tn":int(tn),"fn":int(fn)},
  "M3_p95_ms": float(p95)
}, indent=2))
