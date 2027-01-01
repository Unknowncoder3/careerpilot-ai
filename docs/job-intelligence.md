# Job Intelligence Engine

## What is implemented

CareerPilot currently accepts job opportunities entered by the user or pasted from sources they are authorised to access. It does not scrape LinkedIn, Naukri, Internshala, Foundit, or other sites.

### Flow

```mermaid
flowchart TD
    A[User pastes or enters job details] --> B[Validate job fields]
    B --> C[Normalize skills and source metadata]
    C --> D[Create stable job fingerprint]
    D --> E{Duplicate?}
    E -- Yes --> F[Reuse existing job]
    E -- No --> G[Persist job posting]
    F --> H[Load candidate profile and skills]
    G --> H
    H --> I[Explainable weighted match]
    I --> J[Persist score and skill gaps]
    J --> K[Filter and sort recommendations]
    K --> L[User reviews original listing]
    L --> M[User decides whether to apply]
```

## Match scoring

The baseline score is deterministic and explainable. It is a prioritisation aid, not a probability of being hired.

| Dimension | Weight |
|---|---:|
| Required skills | 40 |
| Target-role alignment | 25 |
| Location | 15 |
| Experience compatibility | 10 |
| Salary preference | 10 |
| **Total** | **100** |

Recommendation bands:
- **Apply:** 75–100
- **Review:** 50–74
- **Low match:** 0–49

A score must not replace reading the complete job description. The current role, experience, location, and salary rules are deliberately simple; missing or ambiguous data can reduce confidence. Unknown salary is not treated as a salary mismatch in the baseline.

## API

- `POST /api/v1/jobs` — add a job and calculate a match.
- `GET /api/v1/jobs` — list and filter scored jobs.
- `GET /api/v1/jobs/{job_id}` — fetch a refreshed match.

Example request:

```json
{
  "title": "Junior Data Analyst",
  "company": "Example Analytics",
  "location": "Kolkata, India",
  "description": "Use Python, SQL and Power BI to build reports.",
  "required_skills": ["Python", "SQL", "Power BI"],
  "experience_level": "fresher",
  "salary_min": 360000,
  "salary_max": 600000,
  "salary_period": "yearly",
  "source": "Manual"
}
```

## Next extensions

1. Source adapters for Gmail alerts and user-provided exports.
2. More robust skill taxonomy and semantic matching.
3. Salary normalisation and job freshness.
4. Application status tracking and reminders.
5. OAuth-based provider integrations where permitted.
