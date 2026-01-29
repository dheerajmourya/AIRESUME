from datetime import datetime, timezone
import requests
import time
import json
import re

from openai import OpenAI
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.models.scrap import JobPost


# =====================================================
# OPENAI
# =====================================================
client = OpenAI(
    api_key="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"
)

# =====================================================
# SINGLE AI CALL
# =====================================================
def analyze_job_full(post_text: str):
    prompt = f"""
Extract job details from the post.
Return ONLY valid JSON.

{{
  "job_title_raw": "",
  "job_title_normalized": "",
  "job_category": "",
  "seniority": "",
  "city": "",
  "province": "",
  "country": "South Africa"
}}

Job Post:
{post_text}
"""
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0
        )
        content = response.choices[0].message.content.strip()
        return json.loads(content) if content.startswith("{") else {}
    except Exception as e:
        print("?? AI ERROR:", e)
        return {}

# =====================================================
# APIFY CONFIG
# =====================================================
API_TOKEN = "apify_api_tm4X5drLEyyqg4KyW48yEIUmPRNHCt23KQv4"
ACTOR_ID = "apify~facebook-posts-scraper"
START_URL = f"https://api.apify.com/v2/acts/{ACTOR_ID}/runs?token={API_TOKEN}"

SA_JOB_PAGES = [
    # =======================
    # Facebook Pages
    # =======================
    {"url": "https://www.facebook.com/43airschool"},
    {"url": "https://www.facebook.com/JobsInternshipsAndBursariesInSa"},
    {"url": "https://www.facebook.com/umngenijobseekers"},
    {"url": "https://www.facebook.com/nayilearnership"},
    {"url": "https://www.facebook.com/MabulanaMasekoFoundation"},
    {"url": "https://www.facebook.com/coraoneilrecruitment"},
    {"url": "https://www.facebook.com/ExpressPMB"},
    {"url": "https://www.facebook.com/nuhorizon"},
    {"url": "https://www.facebook.com/Kempstonrecruit"},
    {"url": "https://www.facebook.com/AtripleArecruit"},
    {"url": "https://www.facebook.com/UmjikeloRecruitmentServices"},
    {"url": "https://www.facebook.com/whmrecruitmentadvisors"},
    {"url": "https://www.facebook.com/bestcarerecruitmentservices"},
    {"url": "https://www.facebook.com/parallelrecruitment"},
    {"url": "https://www.facebook.com/JobsGauteng"},
    {"url": "https://www.facebook.com/BogartManGreenacres"},
    {"url": "https://www.facebook.com/jobmail"},
    {"url": "https://www.facebook.com/CareerCircuit2018"},

    # =======================
    # Facebook Profiles
    # =======================
    {"url": "https://www.facebook.com/profile.php?id=61575151223343"},
    {"url": "https://www.facebook.com/muedi.lutendo"},
    {"url": "https://www.facebook.com/profile.php?id=100083932533879"},
    {"url": "https://www.facebook.com/profile.php?id=61559037183886"},
    {"url": "https://www.facebook.com/profile.php?id=61558824938511"},
    {"url": "https://www.facebook.com/profile.php?id=100052308273432"},
    {"url": "https://www.facebook.com/ottismbuyaneii"},
    {"url": "https://www.facebook.com/profile.php?id=61552473002119"},
    {"url": "https://www.facebook.com/profile.php?id=100060537862503"},
    {"url": "https://www.facebook.com/profile.php?id=100071435994250"},
    {"url": "https://www.facebook.com/profile.php?id=61579820441075"},
    {"url": "https://www.facebook.com/profile.php?id=100064252196993"},
    {"url": "https://www.facebook.com/profile.php?id=100080370996983"},
    {"url": "https://www.facebook.com/profile.php?id=100067812654034"},
    {"url": "https://www.facebook.com/profile.php?id=61572169659002"},
    {"url": "https://www.facebook.com/profile.php?id=100070004112778"},
    {"url": "https://www.facebook.com/profile.php?id=61561111139636"},
    {"url": "https://www.facebook.com/profile.php?id=100089732561949"},
    {"url": "https://www.facebook.com/profile.php?id=100064945515112"},
    {"url": "https://www.facebook.com/profile.php?id=100080286691080"},
    {"url": "https://www.facebook.com/profile.php?id=61576019321172"}
]
payload = {
    "startUrls": SA_JOB_PAGES,
    "resultsLimit": 50
}

print("\n?? Starting Apify Scraper...\n")

# =====================================================
# START SCRAPER
# =====================================================
response = requests.post(START_URL, json=payload)
data = response.json()

if "data" not in data:
    print("? Scraper failed")
    exit()

run_id = data["data"]["id"]
print(f"? RUN ID: {run_id}")

# =====================================================
# WAIT FOR COMPLETION
# =====================================================
while True:
    status_res = requests.get(
        f"https://api.apify.com/v2/actor-runs/{run_id}?token={API_TOKEN}"
    ).json()

    status = status_res["data"]["status"]
    print("? Status:", status)

    if status in ["SUCCEEDED", "FAILED", "ABORTED"]:
        break

    time.sleep(3)

# =====================================================
# FETCH POSTS
# =====================================================
dataset_id = status_res["data"]["defaultDatasetId"]
dataset_url = f"https://api.apify.com/v2/datasets/{dataset_id}/items?clean=true&token={API_TOKEN}"
posts = requests.get(dataset_url).json()

# =====================================================
# HELPERS
# =====================================================
JOB_KEYWORDS = ["job", "hiring", "vacancy", "apply", "career"]
EMAIL_REGEX = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"

def extract_email(text):
    match = re.findall(EMAIL_REGEX, text or "")
    return match[0] if match else None

def is_job(text):
    return any(k in text.lower() for k in JOB_KEYWORDS)

# =====================================================
# SAVE TO DATABASE (FIXED)
# =====================================================
db = SessionLocal()
seen_urls = set()
saved = 0
skipped = 0

try:
    for p in posts:
        text = p.get("text", "")
        post_url = p.get("url")

        if not text or len(text) < 50:
            continue

        if not post_url:          # ?? IMPORTANT
            continue

        if post_url in seen_urls: # ?? same run duplicate
            skipped += 1
            continue
        seen_urls.add(post_url)

        if not is_job(text):
            continue

        email = p.get("emails") or extract_email(text)
        if not email:
            continue

        ai = analyze_job_full(text)

        record = JobPost(
            source="facebook",
            country=ai.get("country") or "South Africa",

            job_title_raw=ai.get("job_title_raw"),
            job_title_normalized=ai.get("job_title_normalized"),
            job_category=ai.get("job_category"),
            seniority=ai.get("seniority"),

            city=ai.get("city"),
            province=ai.get("province"),

            email=email,
            phone=p.get("phones"),

            post_url=post_url,  # ? NOW STORED PROPERLY

            job_data={
                "post_text": text,
                "post_url": post_url,
                "shared_link": p.get("sharedUrl"),
                "scraped_at": datetime.now(timezone.utc).isoformat()
            }
        )

        try:
            db.add(record)
            db.flush()   # ?? UNIQUE check immediately
            saved += 1

            if saved % 10 == 0:
                db.commit()
                print(f"? Saved {saved} jobs")

        except IntegrityError:
            db.rollback()
            skipped += 1
            print("?? Duplicate skipped")

    db.commit()

except Exception as e:
    db.rollback()
    print("? DATABASE ERROR:", e)

finally:
    db.close()

print("\n?? PIPELINE COMPLETED")
print(f"? Total saved: {saved}")
print(f"?? Duplicates skipped: {skipped}")

# =====================================================
# SAVE JSON BACKUP
# =====================================================
with open("south_africa_jobs.json", "w", encoding="utf-8") as f:
    json.dump(posts, f, indent=4, ensure_ascii=False)

print("?? south_africa_jobs.json saved")
