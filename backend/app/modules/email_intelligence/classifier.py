import re
from email.utils import parsedate_to_datetime


JOB_ALERT_TERMS = (
    "job alert", "new job", "jobs matching", "job recommendation",
    "job opportunity", "vacancy", "opening", "hiring now", "we are hiring",
    "walk-in interview", "walk in interview", "career opportunity",
)
APPLICATION_TERMS = (
    "application received", "application submitted", "application status",
    "shortlisted", "interview scheduled", "interview invitation",
    "assessment", "your application", "next steps in the hiring",
)
RECRUITER_TERMS = (
    "recruiter", "talent acquisition", "hiring team", "opportunity at",
    "profile shortlisted", "looking for candidates", "your profile",
)
PROMOTION_TERMS = ("unsubscribe", "daily digest", "newsletter", "sponsored", "promoted")


def classify_email(subject: str, sender: str, body: str) -> dict:
    text = f"{subject}\n{sender}\n{body[:12000]}".lower()
    scores = {
        "job_alert": sum(term in text for term in JOB_ALERT_TERMS),
        "application_update": sum(term in text for term in APPLICATION_TERMS),
        "recruiter_message": sum(term in text for term in RECRUITER_TERMS),
        "promotion": sum(term in text for term in PROMOTION_TERMS),
    }
    category, hits = max(scores.items(), key=lambda item: item[1])
    if hits == 0:
        return {"category": "other", "confidence": 0, "suggested_action": "review"}
    confidence = min(95, 55 + hits * 10)
    actions = {
        "job_alert": "review_jobs",
        "application_update": "check_application",
        "recruiter_message": "review_recruiter",
        "promotion": "ignore_or_archive",
    }
    return {"category": category, "confidence": confidence, "suggested_action": actions[category]}


def extract_job_hints(subject: str, body: str) -> dict:
    text = re.sub(r"\s+", " ", f"{subject}. {body[:12000]}").strip()
    role = None
    for pattern in (
        r"(?:role|position|job title)\s*[:\-]\s*([^|.;]{3,100})",
        r"(?:hiring for|opening for|looking for)\s+([^|.;]{3,100})",
    ):
        match = re.search(pattern, text, re.I)
        if match:
            role = match.group(1).strip()
            break
    company = None
    match = re.search(r"(?:company|employer)\s*[:\-]\s*([^|.;]{2,100})", text, re.I)
    if match:
        company = match.group(1).strip()
    return {"job_title_hint": role, "company_hint": company}


def parse_received_date(value: str | None):
    if not value:
        return None
    try:
        return parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        return None
