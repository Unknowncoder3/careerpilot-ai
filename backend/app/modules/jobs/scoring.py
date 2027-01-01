import re

ROLE_ALIASES = {
    "data analyst": {"data analyst", "business analyst", "analytics analyst", "bi analyst"},
    "data scientist": {"data scientist", "machine learning", "ml engineer", "ai analyst"},
    "data engineer": {"data engineer", "etl developer", "analytics engineer"},
    "software engineer": {"software engineer", "backend developer", "python developer", "full stack"},
}


def tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9+#.]+", (value or "").lower()))


def split_values(value: str) -> list[str]:
    return [item.strip() for item in re.split(r"[,;|\n]", value or "") if item.strip()]


def score_job(candidate, candidate_skills: list[str], job) -> dict:
    """Explainable weighted baseline; never treats the score as a hiring probability."""
    candidate_skill_set = {item.strip().lower() for item in candidate_skills}
    required = split_values(job.required_skills)
    description_tokens = tokens(job.description)
    if not required:
        required = [skill for skill in candidate_skills if tokens(skill) & description_tokens]

    matched = [skill for skill in required if skill.lower() in candidate_skill_set]
    missing = [skill for skill in required if skill.lower() not in candidate_skill_set]
    skills_score = round(40 * len(matched) / len(required)) if required else (20 if candidate_skills else 0)

    preferred_roles = split_values(candidate.preferred_roles)
    job_title = (job.title or "").lower()
    role_terms = set()
    for role in preferred_roles:
        role_terms.add(role.lower())
        for canonical, aliases in ROLE_ALIASES.items():
            if role.lower() == canonical or role.lower() in aliases:
                role_terms.update(aliases)
                role_terms.add(canonical)
    role_score = 25 if any(term in job_title for term in role_terms) else 0
    if not role_score and any(term in (job.description or "").lower() for term in role_terms):
        role_score = 12

    preferred_locations = split_values(candidate.preferred_locations)
    location = (job.location or "").lower()
    location_score = 15 if any(place.lower() in location or location in place.lower() for place in preferred_locations) else 0
    if "remote" in location:
        location_score = max(location_score, 15)

    experience = (candidate.experience_level or "fresher").lower()
    job_experience = (job.experience_level or "").lower()
    if not job_experience or "any" in job_experience or "fresher" in job_experience and experience == "fresher":
        experience_score = 10
    elif experience in job_experience or job_experience in experience:
        experience_score = 10
    elif experience == "fresher" and any(term in job_experience for term in ["senior", "lead", "5+"]):
        experience_score = 0
    else:
        experience_score = 5

    salary_score = 5  # Neutral when salary is undisclosed; do not assume it meets the preference.
    if candidate.minimum_monthly_salary and job.salary_max is not None:
        requested = candidate.minimum_monthly_salary
        offered_monthly = job.salary_max if job.salary_period == "monthly" else job.salary_max // 12
        salary_score = 10 if offered_monthly >= requested else 0
    elif not candidate.minimum_monthly_salary:
        salary_score = 10

    total = min(100, skills_score + role_score + location_score + experience_score + salary_score)
    recommendation = "apply" if total >= 75 else "review" if total >= 50 else "low_match"
    explanation_parts = [
        f"Skills: {len(matched)} of {len(required)} listed requirements matched." if required else "No explicit required skills were supplied; skill scoring is limited.",
        "Role title aligns with your target roles." if role_score >= 20 else "Role-title alignment is limited.",
        "Location matches your preferences." if location_score else "Location does not clearly match your preferences.",
        "Experience requirement appears compatible." if experience_score >= 10 else "Check the experience requirement carefully.",
        "Salary is not disclosed, so your salary preference cannot be verified." if job.salary_max is None and candidate.minimum_monthly_salary else ("Listed salary meets your minimum." if salary_score >= 10 else "Listed salary is below your minimum."),
    ]
    return {
        "score": total, "skills_score": skills_score, "role_score": role_score,
        "location_score": location_score, "experience_score": experience_score,
        "salary_score": salary_score, "matched_skills": matched, "missing_skills": missing,
        "recommendation": recommendation, "explanation": " ".join(explanation_parts),
    }
