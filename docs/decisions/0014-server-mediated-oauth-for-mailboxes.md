# ADR-0014: Move mailbox OAuth to the server so tokens can persist

- **Date:** recorded 2026-12-29; decided when Order Email Scan was hardened
- **Status:** Accepted
- **Decided by:** Erik
- **Reconstructed** from commit `990df8f` and the commits that followed it.

## Context

Order Email Scan reads supplier order confirmations from Gmail or Outlook.
The first implementation did OAuth in the browser, with the frontend talking
to Gmail and Microsoft Graph directly.

That forced a re-prompt on every scan, and the cause was not fixable on the
client: **neither Google Identity Services' nor MSAL.js's browser-only token
clients expose a refresh token.** Persisting a connection was only possible
once the `authorization_code` exchange happened server-side.

## Decision

Move the whole OAuth flow to the backend. An `email_accounts` table stores
provider, address, status, and a refresh token **encrypted at rest with
Fernet**. Tokens renew silently. A rejected refresh marks the account
`needs_reauth` rather than failing silently.

`gmail_service.py` and `outlook_service.py` hold the OAuth and mail-API logic
that was previously duplicated across two frontend provider adapters.

## Rejected

| Option | Why not |
|---|---|
| Keep browser-only OAuth, accept re-prompting | A consent popup before every scan. The feature exists to save effort; this spends it back. |
| Store the access token and accept expiry | Access tokens last an hour. Same problem, hidden until the next day. |
| Ask Patti to paste an app password | Not offered by either provider for this, and a credential she would have to manage. |
| Store refresh tokens unencrypted | They are long-lived mailbox access. Encrypted at rest is the minimum. |

## Consequences

Requires `TOKEN_ENCRYPTION_KEY` plus `GOOGLE_CLIENT_ID`/`SECRET` and/or
`MICROSOFT_CLIENT_ID`/`SECRET` — and specifically a **Web platform
registration with a client secret**, not the SPA-only registration the
client-side flow used. That is a setup step that cannot be skipped, and it is
documented in `backend/.env.example`.

The OAuth callback route is necessarily **unauthenticated**, because the popup
navigates directly from the provider to it. 

Multiple mailboxes can be connected at once, which was not possible before.

The move also surfaced a run of error-reporting bugs — silent Outlook
failures, a raw 500 on callback errors, a popup that auto-closed on failure
so the error was never readable. Those are the subject of
[ADR-0015](0015-errors-name-the-real-cause.md).

## What would reverse this

Nothing. The constraint that forced it — no refresh token from browser-only
clients — is a property of the providers' SDKs.
