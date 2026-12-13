# GuardianAI — ICT Group Project

GuardianAI is a classroom prototype that demonstrates a school-safety workflow using Python, OpenCV, a Decision Tree classifier, a browser dashboard, local snapshots, and optional Gmail API notifications.

> **Important:** This is an educational prototype, not a validated kidnapping detector, emergency service, or production security system. Its dataset is synthetic. Camera detections can be missed or false. Every event requires human verification. Do not use this prototype to monitor real children or make real safeguarding decisions.

## Group members

| Roll number |
| --- |
| bscs26080 |
| bscs26106 |
| bscs26084 |
| bscs26041 |
| bscs26074 |

## Project package

The cleaned project archive, `GuardianAI_Public_GitHub_Package_CLEAN.zip`, has been prepared separately for this repository. It contains the Python server, model, synthetic dataset, HTML/CSS/JavaScript dashboard, tests, Windows launch scripts, Gmail OAuth setup helper, and detailed documentation.

**Repository upload status:** The README and `.gitignore` are committed here. The project archive still needs to be uploaded to this repository using GitHub's **Add file → Upload files** option. The archive contains a top-level `GuardianAI/` folder.

## Technologies

- Python
- OpenCV HOG + SVM person detector (advisory only; can miss or mis-detect people)
- scikit-learn Decision Tree classifier
- HTML, CSS and JavaScript
- Gmail API with OAuth 2.0 (optional, send-only scope)

## Windows quick start

1. Install Python 3.10 or newer (Python 3.11/3.12 recommended).
2. Extract the project archive into a normal writable folder.
3. For dashboard-only mode, run `START_WINDOWS.bat` from the extracted `GuardianAI` folder.
4. For optional email notifications, follow the Gmail API OAuth instructions in `GuardianAI/README.md`, configure the local recipient file, and run `START_GMAIL_OAUTH.bat`.
5. Open `http://127.0.0.1:8000` in Chrome or Edge. Keep the terminal open while using the dashboard.

## Tests

From the extracted `GuardianAI` folder, run:

```powershell
python -m unittest -v
```

## Privacy and security

- Never commit `credentials.json`, `token.json`, `.env`, `recipient.local.txt`, passwords, OAuth tokens, or private snapshots.
- Use only consenting adult volunteers for classroom demonstrations.
- Snapshot saving is opt-in. Keep demonstration images private and delete them when no longer needed.
- Email notifications are staff-review demo messages only. They do not dispatch emergency services and must not be relied on as the only response channel.
- The server binds to `127.0.0.1`; do not expose it to the public internet.

## Demo video

No demo video was included with the supplied project files. Add one later only after recording a consent-based demonstration that contains no credentials, private email information, or identifiable images of children.
