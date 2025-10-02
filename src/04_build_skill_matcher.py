import pandas as pd, pathlib

def main():
    path = "data/ref/skills.csv"
    if not pathlib.Path(path).exists():
        print("skills.csv missing; creating a starter file.")
        pd.DataFrame({"skill": [
            "python","sql","pyspark","spark","airflow","docker","kubernetes",
            "aws","gcp","azure","machine learning","statistics","nlp",
            "tableau","power bi","hadoop","linux","git"
        ]}).to_csv(path, index=False)
    print("Skill list at", path)

if __name__ == "__main__":
    main()
