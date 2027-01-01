# CareerPilot AI Data Flow

## Job-email to recommendation

```mermaid
flowchart TD
    A[Gmail job alert] --> B[Read-only Gmail adapter]
    B --> C[Raw message metadata and content]
    C --> D[Email classifier]
    D --> E{Recruitment-related?}
    E -- No --> F[Archive analysis result]
    E -- Yes --> G[Job description extractor]
    G --> H[Normalize job fields]
    H --> I[Duplicate detection]
    I --> J[Persist job]
    J --> K[Candidate eligibility filters]
    K --> L[Skills and semantic matching]
    L --> M[Explainable recommendation]
    M --> N[Dashboard notification]
    N --> O[Human review]
    O --> P[User applies on source website]
    P --> Q[Application status tracked]
```

## Recruiter workflow

```mermaid
flowchart TD
    A[Permitted professional information] --> B[Normalize profile]
    B --> C[Recruitment role classifier]
    C --> D[Hiring-domain relevance]
    D --> E[Evidence-backed confidence]
    E --> F[Personalized message draft]
    F --> G[Approval queue]
    G --> H[User sends message manually]
    H --> I[Connection and follow-up tracking]
```

## Data minimization
Store source IDs, timestamps, extracted fields, and only the message content required for the feature. Avoid storing unrelated personal email content. Deduplicate by provider ID and normalized job fingerprint. Retain audit events for user-approved external actions.
