import requests
from fastapi import APIRouter

router = APIRouter(prefix="/jobs", tags=["Jobs"])

ADZUNA_APP_ID = "16e905db"
ADZUNA_APP_KEY = "051d4ee975c4049119b95c3c581ad21a"

BASE_URL = "https://api.adzuna.com/v1/api/jobs"

# Supported Countries
VALID_COUNTRIES = {
    "au", "at", "br", "ca", "fr", "de", "in", "it","sa",
    "mx", "nl", "nz", "pl", "sg", "za", "ch", "uk", "us"
}


@router.get("/search")
def search_jobs(
    query: str,
    location: str = "",
    page: int = 1,
    country: str = "za"      # ? Default = India (NOT GLOBAL)
):
    """
    Global job search only when country=global.
    Otherwise use selected country.
    """

    # ?? If user types country=global ? search all countries
    if country == "global":
        results = []
        for ct in VALID_COUNTRIES:
            url = f"{BASE_URL}/{ct}/search/{page}"

            params = {
                "app_id": ADZUNA_APP_ID,
                "app_key": ADZUNA_APP_KEY,
                "what": query,
                "where": location,
                "results_per_page": 20,
                "max_days_old": 7  # hide expired jobs
            }

            response = requests.get(url, params=params)
            if response.status_code == 200:
                data = response.json()
                if data.get("results"):
                    results.extend(data["results"])

        return {
            "status": True,
            "message": "Global job results",
            "total": len(results),
            "data": results
        }

    # ?? Country-specific job search
    if country not in VALID_COUNTRIES:
        return {"status": False, "message": f"Invalid country code: {country}"}

    url = f"{BASE_URL}/{country}/search/{page}"

    params = {
        "app_id": ADZUNA_APP_ID,
        "app_key": ADZUNA_APP_KEY,
        "what": query,
        "where": location,
        "results_per_page": 20,
        "max_days_old": 7
    }

    response = requests.get(url, params=params)

    if response.status_code != 200:
        return {
            "status": False,
            "message": "Adzuna API error",
            "code": response.status_code
        }

    return {
        "status": True,
        "message": "Country job results",
        "data": response.json()
    }
