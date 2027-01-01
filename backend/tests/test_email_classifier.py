from app.modules.email_intelligence.classifier import classify_email, extract_job_hints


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
        "Your application was shortlisted. Interview scheduled.",
    )
    assert result["category"] == "application_update"
    assert result["suggested_action"] == "check_application"


def test_unknown_email_is_reviewed_not_dropped():
    result = classify_email("Hello", "friend@example.com", "See you tomorrow.")
    assert result == {"category": "other", "confidence": 0, "suggested_action": "review"}


def test_job_hints_are_extracted_from_explicit_labels():
    result = extract_job_hints(
        "Hiring update",
        "Role: Junior Data Analyst. Company: Example Analytics.",
    )
    assert result["job_title_hint"] == "Junior Data Analyst"
    assert result["company_hint"] == "Example Analytics"
