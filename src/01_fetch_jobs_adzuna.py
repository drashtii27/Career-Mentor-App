# src/01_fetch_jobs_adzuna.py
import os, json, time, pathlib, datetime as dt, requests
from requests.adapters import HTTPAdapter, Retry
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env", override=True)
APP_ID  = os.getenv("ADZUNA_APP_ID")
APP_KEY = os.getenv("ADZUNA_APP_KEY")

# Tuning knobs (env overrides allowed)
MAX_PAGES        = int(os.getenv("ADZUNA_MAX_PAGES", "40"))
RESULTS_PER_PAGE = int(os.getenv("ADZUNA_RESULTS_PER_PAGE", "50"))
QUERY            = os.getenv(
    "ADZUNA_QUERY",
    'data, analytics, "machine learning", "data engineer", "data scientist", " computer engineering", "artificial intelligence" '
)
COUNTRY          = os.getenv("ADZUNA_COUNTRY", "us")
WHERE            = os.getenv("ADZUNA_WHERE", "United States")
SORT_BY          = os.getenv("ADZUNA_SORT", "date")

BASE = f"https://api.adzuna.com/v1/api/jobs/{COUNTRY}/search/{{page}}"
HEADERS = {"User-Agent": "career-mentor-student/1.0"}

# --- robust HTTP session with retries (handles 502, 503, 504, 429, 500) ---
session = requests.Session()
retry_cfg = Retry(
    total=5,               # total attempts
    backoff_factor=1.5,    # exponential: 0, 1.5s, 3s, 4.5s, ...
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"],
    raise_on_status=False,
)
session.mount("https://", HTTPAdapter(max_retries=retry_cfg))
session.mount("http://",  HTTPAdapter(max_retries=retry_cfg))

def ensure_dir(p): pathlib.Path(p).mkdir(parents=True, exist_ok=True)

def fetch_page(page:int) -> dict:
    params = {
        "app_id": APP_ID,
        "app_key": APP_KEY,
        # Adzuna supports either `what` or `what_or`. We’ll use what_or for OR semantics.
        "what_or": QUERY,
        "where": WHERE,
        "results_per_page": RESULTS_PER_PAGE,
        "sort_by": SORT_BY,
        "content-type": "application/json",
    }
    url = BASE.format(page=page)
    r = session.get(url, params=params, headers=HEADERS, timeout=30)
    # Don't crash on 5xx; return empty to allow loop to continue
    if r.status_code >= 400:
        print(f"[warn] HTTP {r.status_code} on page {page} → {r.url}")
        return {}
    try:
        return r.json()
    except Exception as e:
        print(f"[warn] JSON parse failed on page {page}: {e}")
        return {}

def main():
    assert APP_ID and APP_KEY, "Set ADZUNA_APP_ID and ADZUNA_APP_KEY in your environment (.env)"

    date_str = dt.date.today().isoformat()
    out_dir = f"data/bronze/jobs/date={date_str}"
    ensure_dir(out_dir)
    out_path = f"{out_dir}/adzuna.jsonl"

    seen = set()
    kept = 0
    with open(out_path, "w", encoding="utf-8") as f:
        for page in range(1, MAX_PAGES + 1):
            data = fetch_page(page)
            if not data:
                # Skip this page (likely transient 5xx). Small wait before next page.
                time.sleep(1.0)
                continue

            if page == 1:
                print(f"Top-level keys: {list(data.keys())}")
                if "count" in data:
                    print(f"Count: {data['count']}")

            results = data.get("results", [])
            print(f"Page {page}: {len(results)} results")

            if not results:
                # no more results—stop early
                break

            for job in results:
                jid = str(job.get("id"))
                if not jid or jid in seen:
                    continue
                seen.add(jid)

                rec = {
                    "id": jid,
                    "title": job.get("title"),
                    "company": job.get("company", {}).get("display_name"),
                    "location": job.get("location", {}).get("display_name"),
                    "latitude": job.get("latitude"),
                    "longitude": job.get("longitude"),
                    "description": job.get("description"),
                    "category": job.get("category", {}).get("label"),
                    "salary_min": job.get("salary_min"),
                    "salary_max": job.get("salary_max"),
                    "created": job.get("created"),
                    "redirect_url": job.get("redirect_url"),
                }
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                kept += 1

            # Be nice to the API
            time.sleep(0.5)

    print(f"Wrote {kept} unique jobs to {out_path}")

if __name__ == "__main__":
    main()
