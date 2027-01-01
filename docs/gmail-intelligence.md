# Gmail Intelligence

## Read-only integration

CareerPilot requests only the Gmail OAuth scope `https://www.googleapis.com/auth/gmail.readonly`. It does not send, modify, archive, label, or delete messages.

The initial sync reads up to 50 messages from the last 30 days. Message bodies are processed in memory and are not persisted. Stored data includes sender, subject, date, Gmail IDs, Gmail snippet, classification results and structured job-opportunity fields.

## Email classification

The current deterministic keyword classifier recognises:

| Category | Suggested next action |
|---|---|
| Job alert | Review jobs |
| Recruiter message | Review recruiter |
| Application update | Check application |
| Interview | Prepare for interview |
| Assessment | Complete assessment |
| Offer | Review offer |
| Rejection | Review outcome |
| Promotion | Ignore or archive |
| Other | Review manually |

Confidence is a heuristic indicator from keyword evidence, not a calibrated probability or an AI model prediction. Users should inspect original messages before acting.

## Job opportunity extraction

For job-alert messages, the extractor looks for:
- Job title / role
- Company
- Location
- Salary text
- Application deadline text
- Application URL
- Skills from a small editable baseline vocabulary

An extracted opportunity is stored separately from the email record. It starts with `pending` review status. Incomplete title/company extraction is shown as uncertain and cannot be converted into a Job Discovery record until reviewed and corrected by the user through the existing manual job-entry flow.

When sufficient title and company data exist, the user can add the opportunity to Job Discovery. This creates or reuses a job posting and runs the existing candidate match engine. This action is always user-triggered.

## Data flow

```mermaid
flowchart TD
    A[Gmail read-only sync] --> B[Parse headers and body in memory]
    B --> C[Keyword email classifier]
    C --> D[Career email record]
    B --> E[Job detail extractor]
    E --> F[Structured email opportunity]
    F --> G[Pending user review]
    G --> H{User action}
    H -->|Dismiss| I[Mark dismissed]
    H -->|Add to Job Discovery| J[Create or reuse job posting]
    J --> K[Candidate matching engine]
```

## API

- `GET /api/v1/integrations/gmail/status`
- `GET /api/v1/integrations/gmail/connect`
- `GET /api/v1/integrations/gmail/callback`
- `POST /api/v1/integrations/gmail/sync`
- `GET /api/v1/integrations/gmail/emails`
- `GET /api/v1/integrations/gmail/opportunities`
- `PATCH /api/v1/integrations/gmail/opportunities/{id}/review`
- `POST /api/v1/integrations/gmail/opportunities/{id}/convert`
- `DELETE /api/v1/integrations/gmail/disconnect`

## Google Cloud setup

1. Enable Gmail API in Google Cloud Console.
2. Configure the OAuth consent screen and add your account as a test user while in Testing mode.
3. Create a Web application OAuth client.
4. Set the authorised redirect URI to `http://localhost:8000/api/v1/integrations/gmail/callback`.
5. Set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`, and a persistent strong `SECRET_KEY` in the root `.env`.
6. Never commit the `.env` file or share the client secret or OAuth tokens.

## Limitations and production checklist

- The classifier and extractor are deterministic baselines, not an LLM.
- Extraction is heuristic and must be reviewed against the source email.
- The current sync reads at most 50 messages per run from the last 30 days; pagination and incremental history sync are future improvements.
- Before multi-user deployment, add authentication, per-user data isolation, managed key storage, OAuth CSRF/session controls, audit logs, retention settings, migrations and rate limits.
