# dags/career_pipeline_dag.py
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
import os


# >>> EDIT THIS: set your absolute project path <<<
PROJECT_DIR = os.environ.get("CAREER_PROJECT_DIR", os.path.expanduser("~/Desktop/career-mentor"))

VENV = f"{PROJECT_DIR}/.venv/bin/activate"
VENV_PY = f"{PROJECT_DIR}/.venv/bin/python"
default_args = {
    "owner": "student",
    "retries": 0,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="career_pipeline_daily",
    start_date=datetime(2025, 9, 1),
    schedule="0 6 * * *",   # every day at 06:00; set "None" to disable schedule
    catchup=False,
    default_args=default_args,
    tags=["career-mentor"],
) as dag:

    fetch = BashOperator(
        task_id="fetch_jobs",
        bash_command=f"cd {PROJECT_DIR} && source {VENV} && python src/01_fetch_jobs_adzuna.py"
    )

    clean = BashOperator(
        task_id="clean_jobs",
        bash_command=f"cd {PROJECT_DIR} && source {VENV} && python src/03_clean_jobs_spark.py"
    )

    build_skills = BashOperator(
        task_id="build_skills_list",
        bash_command=f"cd {PROJECT_DIR} && source {VENV} && python src/04_build_skill_matcher.py"
    )

    extract_skills = BashOperator(
        task_id="extract_skills",
        bash_command=f"cd {PROJECT_DIR} && source {VENV} && python src/05_extract_skills_from_jobs.py"
    )
    load_pg = BashOperator(
    task_id="load_postgres",
    bash_command=f"cd {PROJECT_DIR} && {VENV_PY} src/07_load_to_postgres.py",
    )
    # order
    fetch >> clean >> build_skills >> extract_skills >> load_pg
