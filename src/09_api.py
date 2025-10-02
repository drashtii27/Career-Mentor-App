from fastapi import FastAPI, Query
import uvicorn, pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

app = FastAPI(title="Career Mentor")

jobs = pd.read_parquet("data/silver/jobs")
skills = pd.read_csv("data/gold/job_skills.csv")
skill_str = (skills.groupby("job_id")["skill"].apply(lambda s: " ".join(sorted(set(s))))).reset_index()
J = jobs.merge(skill_str, on="job_id", how="left").fillna({"skill":""})

vec = TfidfVectorizer()
X = vec.fit_transform(J["skill"])

@app.get("/recommend")
def recommend(user_skills: str):
    q = " ".join([s.strip().lower() for s in user_skills.split(",")])
    qv = vec.transform([q])
    sims = cosine_similarity(qv, X).ravel()
    top = J.iloc[sims.argsort()[::-1][:10]]
    return top[["title","company","location","salary_mid","url"]].to_dict("records")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
