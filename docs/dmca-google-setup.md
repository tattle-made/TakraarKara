# DMCA: Google setup and rules

This page covers Google's side of the DMCA tool: how to set up the Google Cloud project that the app uses, and the rules Google applies to it. For what the app's own code does with Google (the connection flow, tokens, Drive), see [section 6 of the DMCA docs](dmca.md#6-google-integration).

**A note on the word "app":** Google's pages and screens call a Google Cloud project an "app" (Internal app, Trusted app, App name). In this document, "app" in Google's rules (sections 3 and 4) means **our Google Cloud project**. Everywhere else, "the app" means the DMCA tool itself.

## Contents

1. [Overview](#1-overview)
2. [Setting up the Google Cloud project](#2-setting-up-the-google-cloud-project)
3. [Google's rules for an Internal app](#3-googles-rules-for-an-internal-app)
4. [Workspace admin controls](#4-workspace-admin-controls)
5. [Sending limits](#5-sending-limits)
6. [Switching the Google account or client](#6-switching-the-google-account-or-client)
7. [Checking the setup by hand](#7-checking-the-setup-by-hand)
8. [References](#8-references)

---

## 1. Overview

- The app needs a Google Cloud project with an OAuth client. The client's id and secret go in `.env`.
- The project is created under the organisation's Google Workspace and set to **Internal**, so only accounts in that organisation can connect.
- One shared mailbox in the organisation is connected once, on the Config page. Every email is sent from it, and every document is stored in its Drive.
- Each environment has its own project, in the organisation that owns its mailbox.

---

## 2. Setting up the Google Cloud project

All of this is done once per project, at [console.cloud.google.com](https://console.cloud.google.com). Sign in with an account **in the organisation's Workspace**, not a personal Gmail account. You don't have to be a Workspace admin: by default, every user in the domain can create projects in its organisation.

### Create the project

1. In the top bar, click **Select a project**, then **New project**.
2. Fill in the form:
   - **Project name:** for example `dmca-staging`. The name can be changed later.
   - **Project ID:** generated from the name. Check it before creating the project, because it **can't** be changed later.
   - **Organization:** pick the organisation's domain, not "No organization". This can't be changed later, and it is what makes the **Internal** audience available.
   - **Parent resource:** where in the organisation the project sits: the organisation itself, or a folder inside it. Pick the organisation unless the admin uses folders. The project can be moved into a folder later.
3. Click **Create**, and make sure the new project is selected in the top bar.

### Enable the APIs

1. Go to **APIs & Services** → **Library**.
2. Open **Gmail API** and click **Enable**.
3. Open **Google Drive API** and click **Enable**.

Enabling an API only allows the project to call it. Whether the organisation lets the app use Gmail and Drive is decided separately, by the Workspace admin (see [section 4](#4-workspace-admin-controls)).

### Set up the consent screen (Google Auth Platform)

1. Go to **APIs & Services** → **OAuth consent screen**. This opens **Google Auth Platform**. Click **Get started**.
2. Fill in the wizard:
   - **App name:** for example `DMCA Takedown (Staging)`. The user sees this name when connecting, and it is also shown in the account's list of connected apps and in the Workspace admin's list of apps. It can be changed later under **Branding**.
   - **User support email:** a contact address in the organisation.
   - **Audience:** **Internal**.
   - **Contact info:** a contact address in the organisation.
3. Agree to the policy and click **Create**.

### Declare the scopes

1. In Google Auth Platform, go to **Data access** → **Add or remove scopes**.
2. Tick these four scopes:
   - `openid`
   - `https://www.googleapis.com/auth/userinfo.email`
   - `https://www.googleapis.com/auth/gmail.send` (listed as a sensitive scope)
   - `https://www.googleapis.com/auth/drive.file`
3. Click **Update**, then **Save**.

The scopes the app actually asks for come from our code (`SCOPES` in `backend/app/services/google_auth.py`), not from this list. This list is a declaration that Google uses when it reviews an app. An Internal app isn't reviewed, so connecting works even if the list is empty. It is still worth filling in, because it records what the app uses, and it is needed if the project ever becomes External.

### Create the OAuth client

1. In Google Auth Platform, go to **Clients** → **Create client**.
2. Fill it in:
   - **Application type:** **Web application**.
   - **Name:** for example `dmca-backend`. Only people in the console see it.
   - **Authorized JavaScript origins:** leave empty. The browser never talks to Google directly; only the backend does.
   - **Authorized redirect URIs:** add the backend's callback for this environment, for example `http://localhost:8000/api/v1/google/callback`. It must match the `GOOGLE_REDIRECT_URI` setting exactly.
3. Click **Create**. Copy the **client id** and **client secret** right away, or download the JSON. Keep that file out of the repo.
4. Put the client id, the client secret and the redirect URI in the environment's `.env` (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`), and restart the backend.

**About redirect URIs:** the list is an allowlist. When the backend sends the user to Google's sign-in page, it includes its own `GOOGLE_REDIRECT_URI`. Google checks that this URL is in the list (otherwise it shows `redirect_uri_mismatch`), and after sign-in it sends the user's browser back to that one URL. So a client can hold several redirect URIs, one per environment, and each environment still gets its own callback. The other choice is one client per environment. That gives each environment its own secret, so a leaked local secret doesn't affect staging, and one client can be deleted or rotated without touching the other. Both work.

---

## 3. Google's rules for an Internal app

**Who can connect.** Only accounts in the project's organisation can authorise an Internal app. Anyone else gets Google's `org_internal` error on the sign-in page.

**No publishing status.** External apps have a publishing status of *Testing* or *In production*. Google states that this doesn't apply to Internal projects, and the console doesn't show it for them. There is nothing to publish.

**No verification.** Google doesn't require OAuth verification for apps that are only used by people in the organisation, and an Internal app isn't shown the "unverified app" screen. Google notes that the app might still need approval from an organisation admin (see [section 4](#4-workspace-admin-controls)).

**How long the connection lasts.** A refresh token has no fixed expiry. Google's 7-day expiry only applies to *External* apps in *Testing* status, so it doesn't affect us. Google lists these cases where a refresh token stops working:
- The user removed the app's access to their account.
- The token wasn't used for six months.
- The account's password was changed. This applies to us because the token includes a Gmail scope.
- The account went over Google's limit of live refresh tokens for one client (currently 100). The oldest token is then invalidated. Each reconnect creates a new token, so this would take 100 reconnects.
- A Workspace admin set Gmail or Drive to *Restricted* for an app that isn't trusted (Google's error is `admin_policy_enforced`).

In any of these cases the DMCA tool marks the connection **broken**, and an admin reconnects on the Config page.

---

## 4. Workspace admin controls

A Workspace admin controls which apps (Google Cloud projects, ours included) can use the organisation's data. This is done in the **Admin console** (admin.google.com), under **Security** → **Access and data control** → **API controls**. This is separate from the Google Cloud console, and only Workspace admins can open it.

- **Restricting a service:** the admin can mark Google services, such as Gmail and Drive, as *Restricted* or leave them unrestricted. Google's page doesn't say which is the default, so ask the admin. When a service is changed to Restricted, apps that aren't trusted stop working, and their tokens are revoked.
- **Access levels for an app:**
  - **Trusted:** can use every service, including restricted ones. Trusting an app overrides a service restriction.
  - **Limited:** can only use unrestricted services.
  - **Blocked:** can't use any Google service.
- **Trust internal apps:** a checkbox under **API controls** → **Settings** → **Internal apps**. When it is ticked, all of the organisation's own apps can use restricted services. Google's page doesn't say exactly which projects count as the organisation's own apps.

**The question to ask the admin before going live:** "Are Gmail or Drive restricted in API controls?"
- If not, nothing else is needed.
- If yes, ask the admin to mark our Google Cloud project as **Trusted**, under **API controls** → **Manage third-party app access**. It is listed there by the App name from the consent screen, with its client id. This works whether or not "Trust internal apps" covers it.

Disconnecting on the Config page only deletes the stored token. To also remove our Google Cloud project's access on Google's side, remove it in the Google account's security settings (**Third-party connections**), or ask the admin to block it.

---

## 5. Sending limits

**Gmail's sending limits** for a Workspace account (the connected mailbox):
- 2,000 messages a day.
- 10,000 recipients a day in total, and 3,000 external recipients a day.
- On a Workspace **trial** account: 500 messages a day.

If the mailbox goes over a limit, it can't send new messages for up to 24 hours. It can still receive email.

**Gmail API quota:** 6,000 quota units per minute per user, and sending one email (`messages.send`) costs 100 units. That is at most 60 sends a minute. The app pauses `SEND_GAP_SECONDS` (3 seconds by default) between sends, which is 20 a minute, so it stays well under this.

---

## 6. Switching the Google account or client

This happens when the connected mailbox changes, or when the app moves to a different Google Cloud project or OAuth client (for example when `.env` gets new client credentials).

- **Disconnect first.** Disconnect on the Config page before changing the client credentials in `.env`. The stored refresh token belongs to the old client. After the switch, Google refuses it, but not necessarily with `invalid_grant`, which is the only error `get_credentials()` treats as "broken". The app would then show Google's raw error instead of **Reconnect**.
- **Old documents stop working.** With the `drive.file` scope, the app can only reach files that it created with the same account. Documents uploaded under the old account or client can't be opened anymore, and a draft that has one of them attached fails to send. Remove such documents from the draft and upload them again. New uploads go into a new Drive folder in the new account, which is created the first time something is uploaded.
- Reconnecting the **same** account with the same client keeps access to its documents.

---

## 7. Checking the setup by hand

After setting up a new project or environment:
1. On the Config page, connect Google with the organisation's mailbox. The Google card should show **Connected** and the mailbox's address.
2. Upload a document to a profile and open it. Check that the folder named by `DRIVE_FOLDER_NAME` appears in the mailbox's Drive with the file inside.
3. Send an email. While `TEST_EMAIL_REDIRECT_TO` is set, it goes to that address.
4. Disconnect and try connecting with an account outside the organisation. Google should show `org_internal`. Then reconnect the mailbox.
5. About a week later, send again without reconnecting, to confirm the connection lasts.

**If connecting fails,** Google's error usually tells you why:

| Error | Cause |
|---|---|
| `redirect_uri_mismatch` | `GOOGLE_REDIRECT_URI` doesn't exactly match a redirect URI on the OAuth client. |
| `org_internal` | The account isn't in the project's organisation. |
| `admin_policy_enforced`, or "blocked by your admin" | A Workspace admin restricted Gmail or Drive, or blocked the app (see [section 4](#4-workspace-admin-controls)). |
| `invalid_client` | The client id or secret is wrong, or the backend wasn't restarted after changing `.env`. |

---

## 8. References

Google's official pages behind this document:

| Topic | Page |
|---|---|
| Audience: Internal and External, `org_internal`, publishing status | [Manage App Audience](https://support.google.com/cloud/answer/15549945) |
| App name and logo on the consent screen | [Manage OAuth App Branding](https://support.google.com/cloud/answer/10311615) |
| Testing, published and verified apps | [OAuth app state overview](https://developers.google.com/identity/protocols/oauth2/production-readiness/overview) |
| When verification isn't needed | [When is verification not needed](https://support.google.com/cloud/answer/13464323) |
| Refresh token expiry and its causes | [Using OAuth 2.0 to Access Google APIs](https://developers.google.com/identity/protocols/oauth2), section "Refresh token expiration" |
| Gmail scopes | [Gmail API scopes](https://developers.google.com/workspace/gmail/api/auth/scopes) |
| Drive scopes | [Google Drive API scopes](https://developers.google.com/workspace/drive/api/guides/api-specific-auth) |
| Admin controls: restricted services, Trusted apps, "Trust internal apps" | [Control which third-party & internal apps access Google Workspace data](https://support.google.com/a/answer/13152743) |
| Gmail sending limits | [Gmail sending limits in Google Workspace](https://support.google.com/a/answer/166852) |
| Gmail API quota | [Gmail API usage limits](https://developers.google.com/workspace/gmail/api/reference/quota) |
