import pandas as pd
import matplotlib.pyplot as plt

jobs = pd.read_parquet("data/silver/jobs")
skills = pd.read_csv("data/gold/job_skills.csv")

print("Rows:", len(jobs), "Unique companies:", jobs['company'].nunique())

jobs['salary_mid'].dropna().plot(kind="hist", bins=30, title="Salary (mid) distribution")
plt.xlabel("USD")
plt.show()

top_skills = skills['skill'].value_counts().head(15)
top_skills.plot(kind="bar", title="Top mentioned skills")
plt.ylabel("# of postings")
plt.show()

jobs['title'].value_counts().head(15).plot(kind="bar", title="Top job titles")
plt.ylabel("# of postings")
plt.show()

jobs.groupby('dt').size().plot(kind="line", title="Postings over time")
plt.ylabel("# postings")
plt.show()
