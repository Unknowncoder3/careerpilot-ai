import re
from urllib.parse import unquote, urlparse, parse_qs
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
BULK_DRIVE_TERMS = ("placement drive", "fasttrack placement", "bulk hiring", "confirmed vacancies", "hiring domains")


def _contains_any(text: str, terms: tuple[str, ...]) -> int:
    return sum(term in text for term in terms)


def classify_email(subject: str, sender: str, body: str) -> dict:
    text = f"{subject}\n{sender}\n{body[:16000]}".lower()
    # Higher-priority transactional events win over generic application/job words.
    rules = [
        ("bulk_hiring_drive", BULK_DRIVE_TERMS, "review_placement_drive"),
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


def _unwrap_tracking_url(raw_url: str) -> str:
    url = raw_url.rstrip(".,);")
    decoded = unquote(url)
    # Extract the destination from common email tracking redirects.
    internshala = re.search(
        r"https?://(?:www\.)?internshala\.com/job/detail/[^\s<>\"']+",
        decoded,
        re.I,
    )
    if internshala:
        destination = internshala.group(0)
        # Tracking systems append /<click-number>/<token> after the destination.
        destination = re.sub(r"/\d+/[A-Za-z0-9_-]{12,}.*$", "", destination)
        return destination.rstrip(".,);")
    parsed = urlparse(decoded)
    for key in ("url", "u", "redirect", "target", "dest"):
        value = parse_qs(parsed.query).get(key, [])
        if value and value[0].startswith(("http://", "https://")):
            return unquote(value[0])
    return url


def _internshala_slug_details(url: str) -> tuple[str | None, str | None]:
    path = unquote(urlparse(url).path).lower()
    match = re.search(r"/job/detail/([^/?]+)", path)
    if not match:
        return None, None
    slug = match.group(1)
    # Typical slug: fresher-remote-rl-engineer-job-at-vedronai...
    role_match = re.search(r"-([a-z0-9-]+?)-job-at-", slug)
    company_match = re.search(r"-job-at-([a-z0-9-]+?)(?:\d{6,}|$)", slug)
    role = role_match.group(1).replace("-", " ").title() if role_match else None
    if role:
        role = re.sub(r"\bRl\b", "RL", role)
    if role:
        role = re.sub(r"^(?:fresher|remote|work from home|wfh)\s+", "", role, flags=re.I)
    company = company_match.group(1).replace("-", " ").title() if company_match else None
    if company and company.lower() == "vedronai":
        company = "VedronAI"
    return role, company


def extract_job_details(subject: str, body: str) -> dict:
    text = re.sub(r"\s+", " ", f"{subject}. {body[:16000]}").strip()
    role = _first_match(text, (
        r"(?:role|position|job title|opening)\s*[:\-]\s*([^|.;]{3,120})",
        r"(?:hiring for|opening for|looking for)\s+([^|.;]{3,120})",
        r"(?:opportunity for)\s+([^|.;]{3,120})",
        r"(?:new job alert|job alert)\s*[:\-]\s*([^|.;]{3,120})",
        r"^([^|.;]{3,100}?\b(?:analyst|scientist|engineer|developer|intern|consultant|associate|manager)\b[^|.;]{0,40})\s*[.\-]",
    ))
    if role and re.search(r"\b(vacancies|openings|domains|opportunities|positions)\b", role, re.I):
        role = None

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
    raw_links = re.findall(r"https?://[^\s<>\]\"']+", body[:16000], re.I)
    links = [_unwrap_tracking_url(link) for link in raw_links]
    apply_url = next((link for link in links if re.search(r"/job/detail/|/jobs?/|/careers?/|/apply", link, re.I)), None)

    url_role, url_company = _internshala_slug_details(apply_url or "")
    if not role and url_role:
        role = url_role
    if not company and url_company:
        company = url_company

    skill_catalog = (
        "Python", "SQL", "Excel", "Power BI", "Tableau", "Machine Learning", "Deep Learning",
        "TensorFlow", "PyTorch", "NLP", "Statistics", "Pandas", "NumPy", "AWS", "Azure",
        "GCP", "Java", "C++", "React", "FastAPI", "Django", "Data Analysis", "Data Engineering",
        "Generative AI", "LLM", "RAG",
    )
    lower = text.lower()
    skills = [skill for skill in skill_catalog if re.search(r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])", lower)]
    return {
        "job_title_hint": role,
        "company_hint": company,
        "location_hint": location,
        "salary_hint": salary,
        "deadline_hint": deadline,
        "apply_url_hint": apply_url,
        "skills_hint": skills,
    }



def extract_bulk_hiring_drive(subject: str, body: str) -> dict | None:
    """Extract campaign-level details without inventing individual vacancies."""
    text = re.sub(r"\\r", "", body or "")
    lower = text.lower()
    if not any(term in lower for term in BULK_DRIVE_TERMS):
        return None

    def section_items(heading: str, next_headings: tuple[str, ...]) -> list[str]:
        match = re.search(
            rf"(?is){re.escape(heading)}\\s*:?\\s*(.*?)(?=\\n\\s*(?:"
            + "|".join(re.escape(item) for item in next_headings)
            + r")\\s*:|\\Z)",
            text,
        )
        if not match:
            return []
        return [re.sub(r"^[-•*]\\s*", "", line).strip()
                for line in match.group(1).splitlines()
                if re.sub(r"^[-•*]\\s*", "", line).strip()]

    domains = section_items("Hiring Domains", ("Compensation", "Hiring Locations", "Joining Timeline", "Who Can Apply", "Next Steps"))
    locations = section_items("Hiring Locations", ("Joining Timeline", "Who Can Apply", "Next Steps"))
    salary = _first_match(text, (
        r"Freshers\\s*:\\s*([^\\n]+)",
        r"Compensation\\s*:?\\s*([^\\n]+)",
    ))
    joining = _first_match(text, (
        r"(?:joining process is scheduled to begin from|joining timeline\\s*:?\\s*)([^\\n.]+)",
    ))
    community_url = None
    for raw in re.findall(r"https?://[^\\s<>\\]\\\"']+", body or "", re.I):
        candidate = _unwrap_tracking_url(raw)
        host = urlparse(candidate).netloc.lower()
        if host and not any(skip in host for skip in ("awstrack.me", "instagram.com", "linkedin.com", "t.me", "rocket2.digitalprominds.com")):
            community_url = candidate
            break
    vacancy_count = _first_match(text, (r"facilitating hiring for\\s+([^\\n,]+)",))
    return {
        "type": "bulk_hiring_drive",
        "campaign_name": "FastTrack Placement Drive 2027" if "fasttrack placement" in lower else (subject or "Bulk hiring drive"),
        "organiser": "JOBAAJ Consultancy" if "jobaaj consultancy" in lower else None,
        "vacancy_summary": vacancy_count,
        "domains": domains,
        "compensation": re.findall(r"(?im)^\\s*[-•]?\\s*((?:Freshers|\\d+\\s+to\\s+\\d+\\s+years? experience|\\d+\\s+or\\s+more\\s+years? experience)\\s*:\\s*[^\\n]+)", text),
        "locations": locations,
        "joining_timeline": joining,
        "company_details": "Not disclosed in the email",
        "community_url": community_url,
        "requires_hr_verification": True,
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



def extract_job_opportunities(subject: str, body: str) -> list[dict]:
    """Extract one reviewable opportunity for each distinct job-detail URL."""
    raw_links = re.findall(r"https?://[^\s<>\]\"']+", body[:30000], re.I)
    results = []
    seen = set()
    for raw_link in raw_links:
        url = _unwrap_tracking_url(raw_link)
        if not re.search(r"/job/detail/|/jobs?/|/careers?/|/apply", url, re.I):
            continue
        if url in seen:
            continue
        seen.add(url)
        details = extract_job_details(subject, "")
        role, company = _internshala_slug_details(url)
        if role:
            details["job_title_hint"] = role
        if company:
            details["company_hint"] = company
        details["apply_url_hint"] = url
        # Only emit a separate opportunity when the link identifies a role
        # and employer. Generic apply/redirect links are not job records.
        if not details.get("job_title_hint") or not details.get("company_hint"):
            continue
        # A digest-wide skill list may describe several roles, so keep skills
        # conservative and derive them from the URL-specific title only.
        title_text = details["job_title_hint"] or ""
        catalog = ("Python", "SQL", "Excel", "Power BI", "Machine Learning",
                   "Deep Learning", "TensorFlow", "PyTorch", "NLP", "Statistics",
                   "Pandas", "NumPy", "Java", "C++", "React", "FastAPI",
                   "Django", "Generative AI", "LLM", "RAG")
        details["skills_hint"] = [
            skill for skill in catalog
            if re.search(r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])",
                         title_text.lower())
        ]
        results.append(details)
    if results:
        return results
    fallback = extract_job_details(subject, body)
    return [fallback] if any(fallback.values()) else []
