# Career Mentor Starter

## Quickstart (Mac/Linux/WSL)
```bash
git clone <your repo>  # or unzip this folder
cd career-mentor-starter

# 1) start Postgres (and optional Elasticsearch)
docker compose up -d

# 2) Python env
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# 3) Secrets
cp .env.example .env   # edit values if you have keys

# 4) Fetch jobs (pick one)
python src/01c_fetch_jobs_remoteok.py      # no key
# or
python src/01b_fetch_jobs_greenhouse.py    # no key
# or (once you have keys)
python src/01_fetch_jobs_adzuna.py
python src/01_fetch_jobs_usajobs.py

# 5) Pipeline
python src/03_clean_jobs_spark.py
python src/04_build_skill_matcher.py
python src/05_extract_skills_from_jobs.py
python src/07_load_to_postgres.py

# 6) EDA
python eda/quick_eda.py
```

## Airflow (optional)
```bash
export AIRFLOW_HOME=$(pwd)/.airflow
airflow db init
airflow users create --username admin --firstname a --lastname b --role Admin --email a@b.com --password admin
airflow webserver -p 8080 &
airflow scheduler &
```
Then trigger `career_pipeline_daily` in the UI.
