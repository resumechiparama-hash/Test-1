# Outlook Inbox Manager

A small local web app to view, search, and triage your Outlook mailbox
(read/unread, flag, archive, delete, reply, compose) via the Microsoft
Graph API. Runs entirely on your machine — no external hosting, no data
stored anywhere but your local token cache.

## 1. Register an app in Azure (one-time, ~5 minutes)

1. Go to https://portal.azure.com → search **"App registrations"** → **New registration**.
2. Name: anything, e.g. `Outlook Inbox Manager`.
3. Supported account types: **Accounts in any organizational directory and personal Microsoft accounts**.
4. Redirect URI: leave blank (not needed for this flow).
5. Click **Register**. Copy the **Application (client) ID** shown on the overview page.
6. Left menu → **Authentication** → scroll to **Advanced settings** → set
   **"Allow public client flows"** to **Yes** → Save.
7. Left menu → **API permissions** → **Add a permission** → **Microsoft Graph** →
   **Delegated permissions** → add: `Mail.ReadWrite`, `Mail.Send`,
   `Calendars.Read`, `User.Read`, `offline_access`. Click **Add permissions**.
   (Personal Microsoft accounts don't need admin consent; work/school
   accounts might — click **Grant admin consent** if you see that option and
   have rights to it.)

## 2. Configure and install

```bash
cp .env.example .env
# edit .env and paste your Application (client) ID into CLIENT_ID

python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 3. Sign in

```bash
python auth_login.py
```

This prints a URL (`https://microsoft.com/devicelogin`) and a short code.
Open the URL in any browser, enter the code, sign in with your Outlook
account, and approve the requested permissions. Your session is cached in
`token_cache.bin` (not committed to git) and silently refreshed — you
generally only need to do this once, and again if the refresh token expires
or is revoked.

## 4. Run the app

```bash
python app.py
```

Open http://localhost:5000

## Features

- Inbox list: sender, subject, preview, time, read/unread state
- Search (subject/body/sender) and unread-only filter
- Per-message actions: mark read/unread, flag, archive, delete, reply
- Compose new messages
- **Digest view**: unread messages grouped by sender, for fast triage
- **Calendar view**: upcoming events (next 1/7/30 days) with time, location,
  and organizer

## Notes / limits (intentionally simple for v1)

- Only the Inbox and Archive folders are wired up (move-to-folder uses the
  well-known `archive` folder ID).
- Reply sends a plain-text reply to all original recipients as-is
  (Graph's `/reply` endpoint) — no rich-text editor.
- Calendar view is read-only (no creating/editing events yet).
- No contacts or rules engine yet — ask if you want those added.

## If you already signed in before adding Calendar view

The app now requests an extra permission (`Calendars.Read`). Re-run
`python auth_login.py` once to re-consent and refresh your cached token —
otherwise the Calendar view will show a 401/sign-in error.
