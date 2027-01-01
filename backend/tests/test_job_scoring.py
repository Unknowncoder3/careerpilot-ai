from types import SimpleNamespace

from app.modules.jobs.scoring import score_job


def test_high_match_scores_and_recommends_apply():
    candidate = SimpleNamespace(
        preferred_roles="Data Analyst, Data Scientist",
        preferred_locations="Kolkata, India",
        experience_level="fresher",
        minimum_monthly_salary=30000,
    )
    job = SimpleNamespace(
        title="Junior Data Analyst",
        location="Kolkata, India",
        description="Python SQL Power BI",
        required_skills="Python|SQL|Power BI",
        experience_level="fresher",
        salary_max=600000,
        salary_period="yearly",
    )
    result = score_job(candidate, ["Python", "SQL", "Power BI"], job)
    assert result["score"] == 100
    assert result["recommendation"] == "apply"
    assert result["missing_skills"] == []


def test_missing_skills_are_explained_and_low_match_not_apply():
    candidate = SimpleNamespace(
        preferred_roles="Data Scientist",
        preferred_locations="Kolkata",
        experience_level="fresher",
        minimum_monthly_salary=30000,
    )
    job = SimpleNamespace(
        title="Senior Java Developer",
        location="Bengaluru",
        description="Java Spring",
        required_skills="Java|Spring",
        experience_level="senior 5+",
        salary_max=None,
        salary_period="yearly",
    )
    result = score_job(candidate, ["Python"], job)
    assert result["missing_skills"] == ["Java", "Spring"]
    assert result["recommendation"] == "low_match"
    assert "Location does not clearly match" in result["explanation"]


def test_undisclosed_salary_is_neutral_not_assumed_to_meet_preference():
    candidate = SimpleNamespace(
        preferred_roles="Data Analyst",
        preferred_locations="India",
        experience_level="fresher",
        minimum_monthly_salary=30000,
    )
    job = SimpleNamespace(
        title="Data Analyst",
        location="India",
        description="Python SQL",
        required_skills="Python|SQL",
        experience_level="fresher",
        salary_max=None,
        salary_period="yearly",
    )
    result = score_job(candidate, ["Python", "SQL"], job)
    assert result["salary_score"] == 5
    assert "cannot be verified" in result["explanation"]
