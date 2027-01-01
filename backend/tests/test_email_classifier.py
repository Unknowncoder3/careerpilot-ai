from app.modules.email_intelligence.classifier import (
    classify_email,
    extract_job_details,
    extract_job_hints,
)


def test_job_alert_is_classified_and_action_suggested():
    result = classify_email(
        "New job alert: Data Analyst",
        "jobs@example.com",
        "We have a new job opportunity. Apply for this vacancy today.",
    )
    assert result["category"] == "job_alert"
    assert result["suggested_action"] == "review_jobs"
    assert result["confidence"] > 0


def test_application_update_is_classified():
    result = classify_email(
        "Your application status",
        "careers@example.com",
        "Your application was received and is being reviewed.",
    )
    assert result["category"] == "application_update"
    assert result["suggested_action"] == "check_application"


def test_interview_has_priority_over_generic_application_update():
    result = classify_email(
        "Interview scheduled for Data Analyst role",
        "recruiter@example.com",
        "Your application has been shortlisted. Interview scheduled for Monday.",
    )
    assert result["category"] == "interview"
    assert result["suggested_action"] == "prepare_interview"


def test_assessment_offer_and_rejection_categories():
    assert classify_email("Online assessment", "hr@example.com", "Complete your coding test")["category"] == "assessment"
    assert classify_email("Offer letter", "hr@example.com", "Congratulations on your offer")["category"] == "offer"
    assert classify_email("Application update", "hr@example.com", "We are not moving forward")["category"] == "rejection"


def test_unknown_email_is_reviewed_not_dropped():
    result = classify_email("Hello", "friend@example.com", "See you tomorrow.")
    assert result == {"category": "other", "confidence": 0, "suggested_action": "review"}


def test_job_details_extract_structured_fields():
    result = extract_job_details(
        "Opening: Junior Data Analyst",
        "Role: Junior Data Analyst. Company: Acme Analytics. Location: Kolkata. "
        "Salary: INR 6 LPA. Skills include Python and SQL. Apply at https://acme.com/careers/apply",
    )
    assert result["job_title_hint"] == "Junior Data Analyst"
    assert result["company_hint"] == "Acme Analytics"
    assert result["location_hint"] == "Kolkata"
    assert result["salary_hint"] is not None
    assert {"Python", "SQL"}.issubset(set(result["skills_hint"]))
    assert result["apply_url_hint"].startswith("https://acme.com/")


def test_job_hints_are_backward_compatible():
    result = extract_job_hints("Hiring update", "Role: Junior Data Analyst. Company: Example Analytics.")
    assert result["job_title_hint"] == "Junior Data Analyst"
    assert result["company_hint"] == "Example Analytics"


def test_interview_priority_beats_generic_application_update_terms():
    result = classify_email(
        "Your application has been shortlisted",
        "recruiter@example.com",
        "Interview scheduled for Tuesday. Your application is under review.",
    )
    assert result["category"] == "interview"


def test_job_title_can_be_extracted_from_job_alert_subject():
    result = extract_job_details(
        "New job alert: Junior Data Analyst",
        "Company: Example Analytics. Location: Kolkata.",
    )
    assert result["job_title_hint"] == "Junior Data Analyst"


def test_internshala_tracking_url_is_unwrapped_and_parsed():
    result = extract_job_details(
        "Top opportunities of the week matching your profile",
        "Apply here: https://et.internshala.com/CL0/https:%2F%2Finternshala.com%2Fjob%2Fdetail%2Ffresher-remote-rl-engineer-job-at-vedronai1798689438%3Futm_source%3Dstudent_digest/1/token",
    )
    assert result["job_title_hint"] == "Rl Engineer"
    assert result["company_hint"] == "Vedronai"
    assert result["apply_url_hint"].startswith("https://internshala.com/job/detail/")
