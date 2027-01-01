import re
from datetime import date
from email.utils import parsedate_to_datetime

JOB_TERMS = (
    "job alert", "new job", "jobs matching", "job recommendation", "job opportunity",
    "vacancy", "opening", "hiring now", "we are hiring", "walk-in interview",
    "walk in interview", "career opportunity", "apply now", "job posting",
)
INTERVIEW_TERMS = ("interview scheduled", "interview invitation", "interview round", "schedule an interview", "interview at", "technical interview")
ASSESSMENT_TERMS = ("assessment", "coding test", "online test", "technical test", "hackerrank", "codility", "online assessment")
OFFER_TERMS = ("offer letter", "employment offer", "offer of employment", "congratulations on your offer", "joining letter")
REJECTION_TERMS = ("regret to inform", "not moving forward", "not selected", "unsuccessful", "application was rejected", "decided to move forward with other")
APPLICATION_TERMS = ("application received", "application submitted", "application status", "shortlisted", "your application", "application has been")
RECRUITER_TERMS = ("recruiter", "talent acquisition", "hiring team", "opportunity at", "looking for candidates", "your profile matches")
PROMOTION_TERMS = ("unsubscribe", "daily digest", "newsletter", "sponsored", "promoted")


def _contains_any(text: str, terms: tuple[str, ...]) -> int:
    return sum(term in text for term in terms)


def classify_email(subject: str, sender: str, body: str) -> dict:
    text = f"{subject}\n{sender}\n{body[:16000]}".lower()
    # Higher-priority transactional events win over generic application/job words.
    rules = [
        ("offer", OFFER_TERMS, "review_offer"),
        ("rejection", REJECTION_TERMS, "review_outcome"),
        ("interview", INTERVIEW_TERMS, "prepare_interview"),
        ("assessment", ASSESSMENT_TERMS, "complete_assessment"),
        ("application_update", APPLICATION_TERMS, "check_application"),
        ("job_alert", JOB_TERMS, "review_jobs"),
        ("recruiter_message", RECRUITER_TERMS, "review_recruiter"),
        ("promotion", PROMOTION_TERMS, "ignore_or_archive"),
    ]
    scored = [(name, _contains_any(text, terms), action) for name, terms, action in rules]
    # Rule order is intentional: specific transactional events (especially
    # interviews and offers) must beat generic "application" wording.
    matched = next((item for item in scored if item[1] > 0), None)
    if not matched:
        return {"category": "other", "confidence": 0, "suggested_action": "review"}
    category, hits, action = matched
    # Conservative confidence: this is a keyword classifier, not a model probability.
    confidence = min(96, 55 + 10 * hits)
    if category in {"interview", "assessment", "offer", "rejection"} and _contains_any(text, ("job", "application", "interview", "assessment", "offer", "recruiter")):
        confidence = min(98, confidence + 5)
    return {"category": category, "confidence": confidence, "suggested_action": action}


def _first_match(text: str, patterns: tuple[str, ...]) -> str | None:
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            value = re.sub(r"\s+", " ", match.group(1)).strip(" .,:;|")
            if value:
                return value[:240]
    return None


def extract_job_details(subject: str, body: str) -> dict:
    text = re.sub(r"\s+", " ", f"{subject}. {body[:16000]}").strip()
    role = _first_match(text, (
        r"(?:role|position|job title|opening)\s*[:\-]\s*([^|.;]{3,120})",
        r"(?:hiring for|opening for|looking for)\s+([^|.;]{3,120})",
        r"(?:opportunity for)\s+([^|.;]{3,120})",
        r"(?:new job alert|job alert)\s*[:\-]\s*([^|.;]{3,120})",
        r"^([^|.;]{3,100}?\b(?:analyst|scientist|engineer|developer|intern|consultant|associate|manager)\b[^|.;]{0,40})\s*[.\-]",
    ))
    company = _first_match(text, (
        r"(?:company|employer|organisation|organization)\s*[:\-]\s*([^|.;]{2,120})",
        r"(?:at|with)\s+([A-Z][A-Za-z0-9& .-]{1,70})(?:\s+(?:is hiring|is looking|for the role))",
    ))
    location = _first_match(text, (
        r"(?:location|work location|job location|based in)\s*[:\-]\s*([^|.;]{2,100})",
    ))
    salary = _first_match(text, (
        r"(?:salary|CTC|compensation|pay range)\s*[:\-]?\s*((?:INR|Rs\.?|₹)?\s?[\d,.]+\s*(?:LPA|Lakh|Lakhs|per annum|PA|per month|monthly)?)",
    ))
    deadline = _first_match(text, (
        r"(?:apply before|application deadline|last date to apply|deadline)\s*[:\-]?\s*([A-Za-z0-9, /-]{6,35})",
    ))
    links = re.findall(r"https?://[^\s<>\]\"']+", body[:16000], re.I)
    apply_url = next((link.rstrip(".,);") for link in links if any(term in link.lower() for term in ("apply", "career", "job", "opening", "vacan"))), None)
    skill_catalog = (
        "Python", "SQL", "Excel", "Power BI", "Tableau", "Machine Learning", "Deep Learning",
        "TensorFlow", "PyTorch", "NLP", "Statistics", "Pandas", "NumPy", "AWS", "Azure",
        "GCP", "Java", "C++", "React", "FastAPI", "Django", "Data Analysis", "Data Engineering",
        "Generative AI", "LLM", "RAG",
    )
    lower = text.lower()
    skills = [skill for skill in skill_catalog if skill.lower() in lower]
    return {
        "job_title_hint": role,
        "company_hint": company,
        "location_hint": location,
        "salary_hint": salary,
        "deadline_hint": deadline,
        "apply_url_hint": apply_url,
        "skills_hint": skills,
    }


def extract_job_hints(subject: str, body: str) -> dict:
    details = extract_job_details(subject, body)
    return {"job_title_hint": details["job_title_hint"], "company_hint": details["company_hint"]}


def parse_received_date(value: str | None):
    if not value:
        return None
    try:
        return parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        return None
