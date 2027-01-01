# Gmail Intelligence

## Scope

CareerPilot's Gmail integration is read-only. It requests only the Google OAuth scope:

`https://www.googleapis.com/auth/gmail.readonly`

It does not send, modify, archive, label, or delete messages. The first sync reads up to 50 messages from the last 30 days. Message bodies are processed in memory for classification but are not persisted; message metadata, Gmail snippet, classification and suggested action are stored locally.

## Google Cloud setup

1. Open Google Cloud Console and create/select a project.
2. Enable the **Gmail API**.
3. Configure the OAuth consent screen. While the app is in testing, add your Gmail address as a test user.
4. Create an OAuth client ID with application type **Web application**.
5. Add this exact authorised redirect URI:

   `http://localhost:8000/api/v1/integrations/gmail/callback`

6. Copy the client ID and client secret into your local `.env` file:

   ```env
   GOOGLE_CLIENT_ID=your-client-id
   GOOGLE_CLIENT_SECRET=your-client-secret
   GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/integrations/gmail/callback
   ```

7. Set a persistent application secret. Generate one with `openssl rand -hex 32` and put it in `SECRET_KEY`. Do not change it after connecting Gmail, because it is used to encrypt the stored OAuth credentials.
8. Never commit `.env` or share the client secret or OAuth token.

Google may require additional consent-screen verification before an app can be used by people outside its configured test users.

## User flow

```mermaid
flowchart TD
    A[User selects Connect Gmail] --> B[Google OAuth consent]
    B --> C[Read-only permission granted]
    C --> D[OAuth callback validates state]
    D --> E[Encrypt and store OAuth credentials]
    E --> F[User selects Sync Gmail]
    F --> G[Fetch recent message metadata and content]
    G --> H[Classify job alert, recruiter, application or other]
    H --> I[Extract lightweight job hints]
    I --> J[Persist snippet and analysis]
    J --> K[Email Intelligence dashboard]
    K --> L[User reviews and decides next action]
```

## API

- `GET /api/v1/integrations/gmail/status`
- `GET /api/v1/integrations/gmail/connect`
- `GET /api/v1/integrations/gmail/callback`
- `POST /api/v1/integrations/gmail/sync`
- `GET /api/v1/integrations/gmail/emails`
- `DELETE /api/v1/integrations/gmail/disconnect`

## Current limitations

- Classification is a transparent keyword baseline, not an LLM judgement.
- The initial sync reads at most 50 messages from the last 30 days.
- Job title/company hints are extracted only from simple explicit labels.
- Email alerts are not automatically converted into job postings yet; user review is required.
- OAuth is intended for the local single-user development MVP. Before multi-user deployment add authentication, per-user authorisation, CSRF/session hardening, rate limits, audit logs and a managed encryption key.
