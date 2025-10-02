import os
import pandas as pd
import sqlalchemy as sa
import streamlit as st

PG_URL = os.getenv("PG_URL", "postgresql+psycopg2://career:career@localhost:5433/careerdb")
engine = sa.create_engine(PG_URL, future=True)

st.title("Career Mentor Demo")

skill = st.text_input("Enter a skill")

if skill:
    with engine.connect() as con:
        result = con.execute(
        sa.text("""
          select j.title, j.company, j.location, j.salary_mid, j.url
          from jobs j
          join job_skills s on j.job_id = s.job_id
          where lower(s.skill) like :pat
          limit 20
        """),
        {"pat": f"%{skill.lower()}%"}
    )
    df = pd.DataFrame(result.fetchall(), columns=result.keys())

    st.dataframe(df, use_container_width=True)
else:
    st.info("Type a skill above to search jobs.")
