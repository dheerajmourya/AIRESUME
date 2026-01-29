from datetime import datetime, timezone
import requests
import time
import json
import re

from openai import OpenAI
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.models.scrap import JobPost

# NEW
from dateutil import parser as date_parser
import spacy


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
        print("? AI ERROR:", e)
        return {}

# =====================================================
# APIFY CONFIG
# =====================================================
API_TOKEN = "apify_api_tm4X5drLEyyqg4KyW48yEIUmPRNHCt23KQv4"
ACTOR_ID = "apify~facebook-posts-scraper"
START_URL = f"https://api.apify.com/v2/acts/{ACTOR_ID}/runs?token={API_TOKEN}"

SA_JOB_PAGES = [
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

DATE_KEYWORDS = [
    # standard
    "closing date",
    "closing",
    "deadline",
    "last date",
    "final date",

    # application related
    "applications close",
    "application closes",
    "application closing",
    "apply before",
    "apply by",
    "apply on or before",
    "apply until",
    "applications end",
    "application deadline",

    # recruitment wording
    "submissions close",
    "submission closes",
    "submission deadline",
    "cv submission",
    "cv submissions close",

    # expiry wording
    "expires on",
    "expiry date",
    "expiring on",

    # informal / social media style
    "closing on",
    "closes on",
    "ends on",
    "ends",
    "till",
    "until",

    # short forms / variations
    "close date",
    "end date",
    "due date",
    "by",

    # government / formal notices
    "no late applications",
    "late applications will not be considered",
    "applications received after",

    # uppercase / common mistakes handled via lower()
]

def extract_email(text):
    match = re.findall(EMAIL_REGEX, text or "")
    return match[0] if match else None

def is_job(text):
    return any(k in text.lower() for k in JOB_KEYWORDS)

def extract_closing_date(text: str):
    text_lower = text.lower()

    if not any(k in text_lower for k in DATE_KEYWORDS):
        return None

    date_matches = re.findall(
        r"\b\d{1,2}\s+[A-Za-z]+\s+\d{4}\b|\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
        text
    )

    for d in date_matches:
        try:
            return date_parser.parse(d, fuzzy=True).date()
        except Exception:
            continue

    return None


# =====================================================
# HYBRID NLP + REGEX SANITIZER
# =====================================================
nlp = spacy.load("en_core_web_sm")

def sanitize_post_text_hybrid(text: str) -> str:
    # REGEX LAYER
    text = re.sub(EMAIL_REGEX, " ", text)
    text = re.sub(r"#\w+", "", text)

    # NLP LAYER
    doc = nlp(text)
    cleaned_tokens = []

    for token in doc:
        if token.is_alpha or token.is_digit or token.is_punct or token.text == "\n":
            cleaned_tokens.append(token.text)

    cleaned_text = " ".join(cleaned_tokens)

    cleaned_text = re.sub(r"\s{2,}", " ", cleaned_text)
    cleaned_text = re.sub(r"\n{2,}", "\n\n", cleaned_text)

    return cleaned_text.strip()

# =====================================================
# SAVE TO DATABASE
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

        if not post_url:
            continue

        if post_url in seen_urls:
            skipped += 1
            continue
        seen_urls.add(post_url)

        if not is_job(text):
            continue

        # ?? Closing date filter
        closing_date = extract_closing_date(text)
        if closing_date:
            today = datetime.now(timezone.utc).date()
            if closing_date < today:
                skipped += 1
                print(
                    f"?? SKIPPED (EXPIRED JOB) | "
                    f"Closing Date: {closing_date} | "
                    f"URL: {post_url}"
                )
                continue

        email = p.get("emails") or extract_email(text)
        if not email:
            continue

        ai = analyze_job_full(text)
        clean_text = sanitize_post_text_hybrid(text)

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

            post_url=post_url,

            job_data={
                "post_text": clean_text,
                "scraped_at": datetime.now(timezone.utc).isoformat()
            }
        )

        try:
            db.add(record)
            db.flush()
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
print(f"?? Total skipped: {skipped}")

# =====================================================
# SAVE JSON BACKUP
# =====================================================
with open("south_africa_jobs.json", "w", encoding="utf-8") as f:
    json.dump(posts, f, indent=4, ensure_ascii=False)

print("?? south_africa_jobs.json saved")
