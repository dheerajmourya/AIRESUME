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
# JOB DESCRIPTION OPTIMIZER (INTEGRATED)
# =====================================================
def optimize_job_description(job_text: str) -> str:
    """
    Optimize job description using OpenAI API directly
    """
    prompt = f"""
You are a professional HR content formatter.

CRITICAL RULES:
1. Use ONLY the information provided in the input - DO NOT add any new content, requirements, or descriptions
2. REMOVE all contact information including:
   - Email addresses
   - Phone numbers
   - Website URLs
   - Any "contact us" or "visit our website" instructions
   - Any "send CV to" or "apply at" external links
   - Remove "please refer to website" or similar phrases
3. LOCATION HANDLING:
   - Extract the location/city/place if mentioned anywhere in the job description
   - If location is clearly mentioned (like "Mumbai", "Bangalore", "New York"), use it
   - If location is not mentioned at all or unclear, write "Remote"
   - Location can be mentioned as: city name, "based in", "office in", "work from", etc.
4. DO NOT add any sections that are not in the original job description
5. DO NOT use a fixed structure - keep the natural flow of the original description
6. Only improve:
   - Grammar and spelling
   - Sentence clarity
   - Professional tone
   - Basic formatting (bold, bullet points where appropriate)
7. Maintain the EXACT same sections and order as provided in the input
8. DO NOT add generic content like "Equal Opportunity Statement" or "Company Overview" unless it's already in the input

Your task: Take the job description below and make it look professional by fixing grammar, removing contact info, and improving readability. Keep the same structure and sections as the original.

---

Input Job Description:
\"\"\"
{job_text}
\"\"\"

Remember: ONLY format what's given. Same sections, same order, no additions. Extract location smartly if mentioned.
"""
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system", 
                    "content": "You are a professional HR content formatter. You ONLY restructure and format job descriptions without adding new content. You remove all contact information and external links."
                },
                {
                    "role": "user", 
                    "content": prompt
                }
            ],
            temperature=0.1
        )
        
        optimized_text = response.choices[0].message.content.strip()
        return optimized_text
        
    except Exception as e:
        print(f"⚠️ Description Optimization Error: {e}")
        return job_text  # Return original if optimization fails

# =====================================================
# SINGLE AI CALL FOR METADATA EXTRACTION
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
        print("❌ AI ERROR:", e)
        return {}

# =====================================================
# APIFY CONFIG
# =====================================================
API_TOKEN = "apify_api_tm4X5drLEyyqg4KyW48yEIUmPRNHCt23KQv4"
ACTOR_ID = "apify~facebook-posts-scraper"
START_URL = f"https://api.apify.com/v2/acts/{ACTOR_ID}/runs?token={API_TOKEN}"

SA_JOB_PAGES = [
#   {"url": "https://www.facebook.com/43airschool"},
#   {"url": "https://www.facebook.com/AtripleArecruit"},
#   {"url": "https://www.facebook.com/BogartManGreenacres"},
#   {"url": "https://www.facebook.com/CareerCircuit2018"},
#   {"url": "https://www.facebook.com/EMS.Employee.Management.Services"},
#   {"url": "https://www.facebook.com/ExpressPMB"},
#   {"url": "https://www.facebook.com/Jen.Recru"},  #......................
  {"url": "https://www.facebook.com/JobsInternshipsAndBursariesInSa"},
  {"url": "https://www.facebook.com/Kempstonrecruit"},
  {"url": "https://www.facebook.com/Letsgetcapetownemployed"},
  {"url": "https://www.facebook.com/MabulanaMasekoFoundation"},
  {"url": "https://www.facebook.com/MntungwaServices"},
  {"url": "https://www.facebook.com/Mohiriles"},
  {"url": "https://www.facebook.com/MultiYouthJobs"},
  {"url": "https://www.facebook.com/NamVacanciesBySEBBY"},
  {"url": "https://www.facebook.com/RMErecruitment"},
  {"url": "https://www.facebook.com/SheldonRecruitment"},
  {"url": "https://www.facebook.com/SPrecruit"},
  {"url": "https://www.facebook.com/UmjikeloRecruitmentServices"},
  {"url": "https://www.facebook.com/VacancyhubSA"},   #.......................
#   {"url": "https://www.facebook.com/bestcarerecruitmentservices"},
#   {"url": "https://www.facebook.com/busi.sammy.94"},
#   {"url": "https://www.facebook.com/cairenessolutions"},
#   {"url": "https://www.facebook.com/coraoneilrecruitment"},
#   {"url": "https://www.facebook.com/hlengiwezungu71"},
#   {"url": "https://www.facebook.com/jobmail"},
#   {"url": "https://www.facebook.com/jobseekers24"},
#   {"url": "https://www.facebook.com/kedi.malope.tsokela"},
#   {"url": "https://www.facebook.com/lithembatheplug"},
#   {"url": "https://www.facebook.com/lurwengu.thandazile"},
#   {"url": "https://www.facebook.com/matuweFriends"},
#   {"url": "https://www.facebook.com/midvaalrecruitment"},
#   {"url": "https://www.facebook.com/muedi.lutendo"},
#   {"url": "https://www.facebook.com/nayilearnership"},
#   {"url": "https://www.facebook.com/nyikohope.nyikohope"},
#   {"url": "https://www.facebook.com/ottismbuyaneii"},
#   {"url": "https://www.facebook.com/pearl.kgomotso.142"},
#   {"url": "https://www.facebook.com/rplmerch"},
#   {"url": "https://www.facebook.com/shareitwit"},
#   {"url": "https://www.facebook.com/tshepo.mbele.397"},
#   {"url": "https://www.facebook.com/umngenijobseekers"},
#   {"url": "https://www.facebook.com/whmrecruitmentadvisors"},

#   {"url": "https://www.facebook.com/profile.php?id=100026049973402"},
#   {"url": "https://www.facebook.com/profile.php?id=100028283577000"},
#   {"url": "https://www.facebook.com/profile.php?id=100049818765139"},
#   {"url": "https://www.facebook.com/profile.php?id=100052308273432"},
#   {"url": "https://www.facebook.com/profile.php?id=100060537862503"},
#   {"url": "https://www.facebook.com/profile.php?id=100064252196993"},
#   {"url": "https://www.facebook.com/profile.php?id=100064686609715"},
#   {"url": "https://www.facebook.com/profile.php?id=100064945515112"},
#   {"url": "https://www.facebook.com/profile.php?id=100065145756959"},
#   {"url": "https://www.facebook.com/profile.php?id=100066752011273"},
#   {"url": "https://www.facebook.com/profile.php?id=100067812654034"},
#   {"url": "https://www.facebook.com/profile.php?id=100070004112778"},
#   {"url": "https://www.facebook.com/profile.php?id=100071435994250"},
#   {"url": "https://www.facebook.com/profile.php?id=100078058840871"},
#   {"url": "https://www.facebook.com/profile.php?id=100079212692405"},
#   {"url": "https://www.facebook.com/profile.php?id=100080286691080"},
#   {"url": "https://www.facebook.com/profile.php?id=100080370996983"},
#   {"url": "https://www.facebook.com/profile.php?id=100083932533879"},
#   {"url": "https://www.facebook.com/profile.php?id=100085370531424"},
#   {"url": "https://www.facebook.com/profile.php?id=100089732561949"},
#   {"url": "https://www.facebook.com/profile.php?id=100089822512857"},
#   {"url": "https://www.facebook.com/profile.php?id=100092958612045"},
#   {"url": "https://www.facebook.com/profile.php?id=61552473002119"},
#   {"url": "https://www.facebook.com/profile.php?id=61552903461759"},
#   {"url": "https://www.facebook.com/profile.php?id=61558824938511"},
#   {"url": "https://www.facebook.com/profile.php?id=61558997913018"},
#   {"url": "https://www.facebook.com/profile.php?id=61559037183886"},
#   {"url": "https://www.facebook.com/profile.php?id=61561111139636"},
#   {"url": "https://www.facebook.com/profile.php?id=61566348826147"},
#   {"url": "https://www.facebook.com/profile.php?id=61572169659002"},
#   {"url": "https://www.facebook.com/profile.php?id=61572345721070"},
#   {"url": "https://www.facebook.com/profile.php?id=61575151223343"},
#   {"url": "https://www.facebook.com/profile.php?id=61576019321172"},
#   {"url": "https://www.facebook.com/profile.php?id=61579820441075"}
]


payload = {
    "startUrls": SA_JOB_PAGES,
    "resultsLimit": 50
}

print("\n🚀 Starting Apify Scraper...\n")

# =====================================================
# START SCRAPER
# =====================================================
response = requests.post(START_URL, json=payload)
data = response.json()

if "data" not in data:
    print("❌ Scraper failed")
    exit()

run_id = data["data"]["id"]
print(f"✅ RUN ID: {run_id}")

# =====================================================
# WAIT FOR COMPLETION
# =====================================================
while True:
    status_res = requests.get(
        f"https://api.apify.com/v2/actor-runs/{run_id}?token={API_TOKEN}"
    ).json()

    status = status_res["data"]["status"]
    print("⏳ Status:", status)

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

        # 🔍 Closing date filter
        closing_date = extract_closing_date(text)
        if closing_date:
            today = datetime.now(timezone.utc).date()
            if closing_date < today:
                skipped += 1
                print(
                    f"⏭️ SKIPPED (EXPIRED JOB) | "
                    f"Closing Date: {closing_date} | "
                    f"URL: {post_url}"
                )
                continue

        email = p.get("emails") or extract_email(text)
        if not email:
            continue

        ai = analyze_job_full(text)
        clean_text = sanitize_post_text_hybrid(text)
        
        # 🎨 OPTIMIZE DESCRIPTION USING INTEGRATED FUNCTION
        optimized_description = optimize_job_description(clean_text)
        print(f"✨ Optimized description for: {ai.get('job_title_raw', 'Unknown Job')}")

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
                "post_text": optimized_description,  # 🎯 AI-optimized description saved here
                "scraped_at": datetime.now(timezone.utc).isoformat()
            }
        )

        try:
            db.add(record)
            db.flush()
            saved += 1

            if saved % 10 == 0:
                db.commit()
                print(f"💾 Saved {saved} jobs")

        except IntegrityError:
            db.rollback()
            skipped += 1
            print("⚠️ Duplicate skipped")

    db.commit()

except Exception as e:
    db.rollback()
    print("❌ DATABASE ERROR:", e)

finally:
    db.close()

print("\n🎉 PIPELINE COMPLETED")
print(f"✅ Total saved: {saved}")
print(f"⏭️ Total skipped: {skipped}")

# =====================================================
# SAVE JSON BACKUP
# =====================================================
with open("south_africa_jobs.json", "w", encoding="utf-8") as f:
    json.dump(posts, f, indent=4, ensure_ascii=False)

print("💾 south_africa_jobs.json saved")



#........................................