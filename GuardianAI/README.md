# Gmail API Integration — Configure Your Own Credentials

GuardianAI supports optional email notifications through the official Google Gmail API using OAuth 2.0 authentication.

Each user can configure GuardianAI with their own Google Cloud project, Gmail account, OAuth credentials, and notification recipient.

**Important:** Every user running their own copy of GuardianAI must create their own OAuth credentials. Do not use another user's `credentials.json` or `token.json`.

## 1. How Email Authentication Works

GuardianAI uses Google's Gmail API instead of traditional SMTP passwords.

The application uses OAuth 2.0 to obtain permission to send emails on behalf of the Gmail account selected during authorization.

GuardianAI requests only the following permission:

`https://www.googleapis.com/auth/gmail.send`

This permission allows the application to send emails. It does not allow GuardianAI to read the user's inbox.

There are two separate email addresses:

- **Sender Email:** The Gmail account that the user authorizes through Google OAuth.
- **Recipient Email:** The email address that receives GuardianAI SOS notifications.

For example:

| Setting | Example |
|---|---|
| Sender | youraccount@gmail.com |
| Recipient | security@example.edu |
| Authentication | Google OAuth 2.0 |
| API | Gmail API |
| Permission | gmail.send |

Users can choose their own sender and recipient addresses.

## 2. Prerequisites

Before configuring email notifications, make sure you have:

- A Google Account with Gmail access.
- Python 3.10.7 or newer.
- Internet access.
- A Google Cloud project.
- The GuardianAI project extracted into a writable folder.

Python 3.11 or 3.12 is recommended for a straightforward installation.

## 3. Create Your Own Google Cloud Project

Each user must create their own Google Cloud project.

**Step 1:** Open Google Cloud Console:

https://console.cloud.google.com/

Sign in using the Google account you intend to use as your email sender.

**Step 2:** Create a project.

1. Click the project selector at the top of the page.
2. Select New Project.
3. Enter a project name, for example `My GuardianAI Project`.
4. Click Create.
5. Select the newly created project.

You can use an existing Google Cloud project if you prefer.

## 4. Enable Gmail API

Open the Gmail API page:

https://console.cloud.google.com/apis/library/gmail.googleapis.com

Make sure your newly created project is selected.

1. Find Gmail API.
2. Click Enable.
3. Wait until Google confirms that the API is enabled.

GuardianAI requires Gmail API to send email notifications.

## 5. Configure Google Auth Platform

Open:

https://console.cloud.google.com/auth/branding

If Google asks you to configure Google Auth Platform, click Get Started.

Enter the following application information:

| Field | Example |
|---|---|
| App name | GuardianAI |
| User support email | Your accessible email address |
| Developer contact email | Your accessible email address |

Save the information.

### Configure the Audience

Open:

https://console.cloud.google.com/auth/audience

For a personal Gmail account:

1. Select External.
2. Save the audience configuration.
3. Find the Test Users section.
4. Click Add Users.
5. Enter the Gmail account that will send GuardianAI notifications.
6. Save the changes.

If the application is configured for an organization-managed Google Workspace environment, Internal may be appropriate for users within that organization.

**Note:** External applications in Testing mode can only be authorized by the users listed as test users.

### Configure Data Access

Open:

https://console.cloud.google.com/auth/scopes

1. Find Add or Remove Scopes.
2. Search for the following permission:

`https://www.googleapis.com/auth/gmail.send`

3. Select the permission.
4. Save the changes.

Do not add unnecessary Gmail permissions.

The gmail.send scope is classified by Google as sensitive. Applications intended for wider public distribution may need to complete Google's OAuth verification requirements.

## 6. Create OAuth Desktop Credentials

Open:

https://console.cloud.google.com/auth/clients

Follow these instructions:

1. Click Create Client.
2. Select Desktop app as the Application Type.
3. Give the client a name, for example `GuardianAI Desktop`.
4. Leave the AI-powered-agent option unchecked for this standard desktop workflow.
5. Click Create.
6. Download the generated JSON credentials file.

Google will provide a file with a name similar to:

`client_secret_123456.apps.googleusercontent.com.json`

Rename this downloaded file to:

`credentials.json`

### Where to Place credentials.json

Place the renamed file in the main GuardianAI project folder, beside `app.py`.

The folder should look like this:

```text
GuardianAI/
│
├── app.py
├── model.py
├── email_oauth.py
├── authorize_gmail.py
│
├── credentials.json
│
├── requirements.txt
├── START_GMAIL_OAUTH.bat
├── START_GMAIL_OAUTH.ps1
├── START_WINDOWS.bat
│
├── data/
├── models/
├── static/
└── Snapshots/
```

Do not place `credentials.json` inside the `static`, `data`, `models`, or `Snapshots` directories.

Do not share this file publicly.

## 7. Configure Your Own SOS Recipient

GuardianAI keeps the recipient address separate from the sender's Google OAuth account.

Inside the main GuardianAI folder, locate:

`recipient.local.txt.example`

Create a copy of this file and rename the copy to:

`recipient.local.txt`

Open `recipient.local.txt` using Notepad.

Replace its example contents with the email address that should receive notifications.

For example:

```text
security@example.edu
```

Save the file.

**Important:** Enter only the recipient email address on one line. Do not include labels such as `Recipient:` or quotation marks.

The file must be located beside `app.py`.

GuardianAI reads the recipient from this local file when the application starts.

### Alternative: Environment Variable

Advanced users can configure the recipient through an environment variable instead.

In Windows PowerShell:

```powershell
$env:GUARDIANAI_RECIPIENT = "security@example.edu"
```

Then launch GuardianAI from the same PowerShell session.

The environment variable takes priority over `recipient.local.txt`.

## 8. Install and Authorize GuardianAI

Once Google Cloud and local recipient configuration are complete, the application is ready for authorization.

Open the extracted GuardianAI folder.

Locate:

`START_GMAIL_OAUTH.bat`

Double-click this file.

The launcher automatically performs the following operations:

1. Checks the Python installation.
2. Creates a local Python virtual environment if required.
3. Installs the dependencies listed in `requirements.txt`.
4. Checks whether `credentials.json` exists.
5. Executes the Gmail OAuth authorization process.
6. Opens Google's authorization page in the browser.
7. Saves the generated authorization token locally.
8. Starts the GuardianAI application.

### Google Authorization

When the browser opens:

1. Sign in using the Gmail account configured as a test user.
2. Check that the application name is GuardianAI.
3. Review the requested Gmail permission.
4. Approve the permission only if the application and requested access match your configuration.

After successful authorization, GuardianAI automatically creates:

`token.json`

This file stores the user's authorization information and is reused on subsequent launches.

Users do not need to manually generate or edit `token.json`.

## 9. Start the GuardianAI Dashboard

After successful authorization, the launcher starts the local server.

Open Chrome or Microsoft Edge and visit:

http://127.0.0.1:8000

Keep the PowerShell window open while using the application.

The dashboard is now ready to use.

## 10. Test Email Notifications

To verify the Gmail integration:

1. Open the GuardianAI dashboard.
2. Find the Release Verification or SOS section.
3. Click Trigger Emergency SOS.
4. Wait for the email status message.
5. Check the configured recipient's inbox.
6. Check the Spam folder if the message does not appear.

A successful request should display a confirmation containing the recipient address.

GuardianAI can also send optional automatic staff-review notifications when its integrated demo event workflow produces an urgent-review decision and the operator has enabled automatic email notifications.

These messages are demonstration notifications and do not represent verified emergencies or emergency-services dispatches.

## 11. Running GuardianAI in the Future

After the initial setup, users do not need to create new Google Cloud projects or download credentials every time.

For subsequent launches:

1. Open the extracted GuardianAI folder.
2. Double-click `START_GMAIL_OAUTH.bat`.
3. Wait for the application server to start.
4. Open http://127.0.0.1:8000.

The application attempts to reuse the existing local authorization token.

Google may require authorization again if the token expires or is revoked.

For External OAuth applications left in Testing mode, refresh tokens requested with Gmail scopes expire after seven days. Users may need to run the authorization launcher again and grant permission.

## 12. Dashboard-Only Mode (Without Email)

Users who do not want to configure Google Cloud can still use GuardianAI's main features.

For dashboard-only mode:

1. Extract the GuardianAI project.
2. Make sure Python is installed.
3. Double-click `START_WINDOWS.bat`.
4. Open http://127.0.0.1:8000.

This mode supports the local dashboard, machine-learning demonstration, webcam features, and local snapshots.

Gmail notifications will not work until OAuth credentials and a local recipient are configured.

## 13. Troubleshooting

| Problem | Recommended solution |
|---|---|
| credentials.json missing | Place the OAuth Desktop app JSON beside app.py. |
| Invalid client | Create or download a Desktop app OAuth client from the correct Google Cloud project. |
| Access blocked | Check that the sender Gmail account is listed as a test user. |
| Gmail API disabled | Enable Gmail API in Google Cloud Console. |
| Missing Gmail permission | Add the exact gmail.send scope under Data Access. |
| Authorization expired | Run START_GMAIL_OAUTH.bat again. |
| Recipient not configured | Create recipient.local.txt and enter a valid destination email address. |
| Email not received | Check the recipient address, inbox, Spam folder, OAuth status, and PowerShell error messages. |
| Port 8000 already in use | Stop the existing GuardianAI server before starting another instance. |
| Webcam not working | Check browser camera permissions and ensure another application is not using the webcam. |

## 14. Security and Privacy Guidelines

GuardianAI follows these important security practices:

- Never upload credentials.json to GitHub.
- Never upload token.json to GitHub.
- Never upload recipient.local.txt to GitHub.
- Never share OAuth access or refresh tokens.
- Never commit personal passwords, API secrets, or private configuration files.
- Keep the `.gitignore` file in the project.
- Do not upload private webcam snapshots.
- Use consenting adult volunteers for classroom demonstrations.
- Delete demonstration photographs when no longer required.

The supplied `.gitignore` excludes common local secrets, Python environments, generated model files, and private snapshots.

However, `.gitignore` does not remove files that have already been committed or protect files uploaded manually through the GitHub website. Always inspect files before publishing.

If credentials are accidentally exposed, revoke the application's Google Account access and replace the affected OAuth credentials.

## 15. Important Google OAuth Information

GuardianAI uses Google's official Gmail API and OAuth 2.0 authorization.

Each user configures their own Google Cloud project and OAuth Desktop client for their local installation.

The project does not require users to share their Gmail passwords or App Passwords.

For a public application used by unrelated users, the application publisher must review Google's OAuth consent, verification, privacy, and user-data requirements. A development project in Testing mode should not be treated as a production-ready public email service.

Official documentation:

- Gmail API Python Quickstart: https://developers.google.com/workspace/gmail/api/quickstart/python
- Gmail API Authorization Scopes: https://developers.google.com/workspace/gmail/api/auth/scopes
- Google OAuth 2.0 Documentation: https://developers.google.com/identity/protocols/oauth2
- Gmail API Authentication Troubleshooting: https://developers.google.com/workspace/gmail/api/troubleshoot-authentication-authorization

## 16. Project Limitations

GuardianAI is an educational classroom prototype, not a production school-surveillance or emergency-response system.

Its machine-learning dataset is synthetic, person detection is advisory, and the experimental exit-line tracker can produce false or missed detections.

Pickup authorization and release status are staff-supplied demonstration values rather than information retrieved from a real school database.

All flagged events require human verification.

The application must not be used to identify, accuse, restrict, or confront people based on automated predictions, or to monitor real children without the required institutional approvals and privacy protections.