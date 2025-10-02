from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, to_timestamp, to_date, lower, trim, regexp_replace,
    when, length, sha2, concat_ws, lit
)
import glob
from pyspark.sql import functions as F, Window

def main():
    spark = (SparkSession.builder.appName("clean_jobs")
             .config("spark.sql.session.timeZone","UTC")
             .getOrCreate())

    paths = glob.glob("data/bronze/jobs/date=*/*.jsonl")
    if not paths:
        raise SystemExit("No bronze job files found. Run a 01_* fetch script first.")

    df = spark.read.json(paths)

    df = df.select(
        col("id").cast("string").alias("job_id"),
        trim(col("title")).alias("title"),
        col("company").alias("company"),
        col("location").alias("location"),
        col("latitude").cast("double").alias("lat"),
        col("longitude").cast("double").alias("lon"),
        col("description").alias("description_raw"),
        col("category").alias("category"),
        col("salary_min").cast("double").alias("salary_min"),
        col("salary_max").cast("double").alias("salary_max"),
        col("created").alias("posted_raw"),
        col("redirect_url").alias("url")
    )

    clean = (df
        .withColumn("title", lower(trim(col("title"))))
        .withColumn("company", trim(col("company")))
        .withColumn("location", trim(col("location")))
        .withColumn("description",
            regexp_replace(lower(col("description_raw")), r"\\s+", " "))
        .drop("description_raw")
        .withColumn("posted_ts", to_timestamp("posted_raw"))
        .withColumn("dt", to_date("posted_ts"))
    )

    clean = clean.withColumn("salary_mid",
        when(col("salary_min").isNotNull() & col("salary_max").isNotNull(),
             (col("salary_min")+col("salary_max"))/2
        ).otherwise(col("salary_max"))
    )

    clean = (clean
        .withColumn("dup_key", sha2(concat_ws("||",
            col("title"), col("company"), col("location")), 256))
        .orderBy(col("posted_ts").desc())
        .dropDuplicates(["dup_key"])
        .drop("dup_key")
    )

    q = clean.approxQuantile("salary_mid", [0.25, 0.75], 0.05)
    if q and len(q) == 2 and q[0] is not None and q[1] is not None:
        q1, q3 = q
        iqr = q3 - q1
        low, high = q1 - 1.5*iqr, q3 + 1.5*iqr
        clean = clean.withColumn("salary_mid",
            when(col("salary_mid").between(low, high), col("salary_mid"))
            .otherwise(lit(None).cast("double"))
        )
    w = Window.partitionBy("job_id").orderBy(F.col("posted_ts").desc_nulls_last())
    clean = (
    clean
    .withColumn("rn", F.row_number().over(w))
    .filter("rn = 1")
    .drop("rn")
)
    (clean.write
      .mode("append")
      .partitionBy("dt")
      .parquet("data/silver/jobs"))

    print("Wrote silver parquet to data/silver/jobs")

if __name__ == "__main__":
    main()
