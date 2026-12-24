# Gmail integration setup

The Gmail bridge uses Google's OAuth 2.0 refresh-token flow and the Gmail API.
It does not store OAuth tokens in the repository. Configure these GitHub Actions
repository secrets before enabling scheduled monitoring:

- `GMAIL_CLIENT_ID`
- `GMAIL_CLIENT_SECRET`
- `GMAIL_REFRESH_TOKEN`

The OAuth grant must include Gmail API scopes `gmail.modify`, `gmail.compose` and `gmail.send`.
Enable the Gmail API in the associated Google Cloud project. Use a dedicated
project mailbox where possible and review Google's OAuth consent and publishing
requirements before granting access.

## Available operations

- `python -m app.gmail_gateway create-drafts`: creates Gmail drafts only for
  registry contacts explicitly marked `contact_verified_by_human: true`.
- `python -m app.gmail_gateway poll`: checks Gmail threads, compares sender
  addresses to the exact known contact and request thread, hashes message bodies,
  and reports candidate permission wording. Matching replies are labeled `SL_Sinhala_AI_Review` in Gmail. It never grants permission.
- `python -m app.gmail_gateway send-approved PATH`: sends one exact message only
  after a content-bound approval record and an interactive terminal confirmation.
  Scheduled workflows cannot send messages.

## Approval evidence limits

An email's wording, sender display name, thread relationship, and attachment
presence are not proof of legal authority. The bridge records evidence signals
and a body hash; a human reviewer must open the original Gmail thread, verify
the rightsholder's identity and authority, inspect the exact resource/scope,
licence, privacy basis and any attachments, and create the project/source
approval records. No dataset is downloaded or trained on by this integration.

The scheduled monitor runs every 15 minutes and requires the OAuth secrets above.
It stores no email body or message metadata in the public repository or workflow
artifacts. The review label is applied inside Gmail. After polling, the workflow
runs the existing fail-closed approval coordinator, which resumes stages 4–12 only
when all required human approval records and reviewed records are present. Until
the OAuth secrets are configured, the workflow cannot access Gmail.
