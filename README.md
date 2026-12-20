# CivicSignal

A demo app for reporting and tracking civic issues in Tamil Nadu: road damage, streetlights, water supply, garbage and drainage. A website built with Python, Streamlit and SQLite, and a mobile app for residents built with Expo (React Native).

**This is an independent prototype, not a Government of Tamil Nadu service.** Reports are not forwarded to any department.

## Run the website

Requires Python 3.11 or newer.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address localhost
```

Open <http://localhost:8501>. `--server.address localhost` keeps other devices on your network out, which matters because the demo passwords below are public.

Everyone signs in on the same page, and the account decides what they see. Residents create their own accounts.

These demo accounts exist only in the local `database.db`, never online:

| Demo account | Email | Password |
|---|---|---|
| Admin | `admin@civicsignal.local` | `Admin@123` |
| Roads & Transport officer | `officer@civicsignal.local` | `Officer@123` |

## Put the website online (free)

The website runs on [Streamlit Community Cloud](https://share.streamlit.io) and keeps its data in [Turso](https://turso.tech), a hosted SQLite service. Both have free plans. Phones use the same link in their browser.

1. Fill in `.streamlit/secrets.toml`: the Turso database URL and token, and an admin email with a password of 12 or more characters. Git never uploads this file.
2. Push the project to a GitHub repository.
3. On share.streamlit.io, choose **Create app**, pick the repository, branch `main` and file `app.py`. Under **Advanced settings**, choose Python 3.12 or newer and paste the contents of `secrets.toml` into **Secrets**.
4. Sign in on the live site with the admin email and password.

Whenever Turso settings are present, the app uses Turso instead of `database.db`, also on your own computer. Online, no demo accounts are created. Staff accounts come only from the `ADMIN_` and `OFFICER_` settings, and are created once: changing a password in the settings later does not change an existing account.

Free-plan limits: the app sleeps after a long time without visitors and wakes in about a minute on the next visit. Check Turso's current free-plan limits on its pricing page.

### Email updates

Residents get an email when their report is received, acknowledged, resolved or closed as not valid. Emails are free through a Gmail account:

1. Use a separate Gmail account for the app, with 2-Step Verification turned on.
2. Create an app password at <https://myaccount.google.com/apppasswords>. This is not the account's normal password.
3. Add to the secrets (locally and on Streamlit):

   ```toml
   EMAIL_ADDRESS = "the-app-account@gmail.com"
   EMAIL_APP_PASSWORD = "the 16-letter app password"
   APP_URL = "https://your-app.streamlit.app"
   ```

Without these settings no emails are sent and everything else works. Gmail limits how many emails an account sends per day, which is plenty for a demo. Real SMS to Indian phones needs DLT registration and costs money per message, so it is not included.

## Run the mobile app

You need [Node.js](https://nodejs.org) 22 or newer and the free **Expo Go** app from the Play Store or App Store. The phone and computer must be on the same Wi-Fi or hotspot.

1. In the project folder, start the API and leave it running. If Windows Firewall asks, allow access on private networks.

   ```sh
   python -m pip install -r requirements-api.txt
   python api.py
   ```

2. In a second terminal, start the app. In PowerShell, use `npm.cmd` and `npx.cmd`.

   ```sh
   cd mobile
   npm install
   npx expo start
   ```

3. Scan the QR code: on Android inside Expo Go, on iPhone with the Camera app. On iPhone, first sign in to the same free Expo account in Expo Go and with `npx expo login`.

If the app says it cannot reach CivicSignal, open `http://<computer address>:8000/api/reports` in the phone's browser. If that fails too, the firewall or the network is blocking the connection.

The app is for residents, in Tamil and English. Staff use the website. Both share `database.db`, so a report sent from a phone appears on the website.

To publish the app, host `api.py` on an https address, set `EXPO_PUBLIC_API_URL` to it, and build with [Expo's build service](https://docs.expo.dev/build/introduction/). The stores need a Google Play or Apple developer account.

## What it does

The website is in Tamil, English, Hindi, Telugu, Malayalam and Kannada. Each signed-in person's choice is remembered, and their emails use it too.

- **Residents** choose an issue, mark the spot on a map, describe it, add a photo and get a reference number. They follow their reports, see the officers' notes, and within 7 days of a fix can confirm it or reopen the report.
- **Officers** see the reports, descriptions and photos for their department. They **acknowledge** a report (In progress), **resolve** it with a required note and an optional "after" photo, or close it as **not valid** with a reason. Supervisors do this for every department.
- **Admins** create, change, disable and reset staff accounts on the **Staff** page, change any status, move reports to another department, export CSV and read the activity log.
- **Anyone** can browse the public board and map, or track a reference. `/track?ref=CS-1042` links straight to a report. Notes and staff names are only shown to the sender and staff.

Reports go to a department by issue type. The deadline is 24, 12 or 4 hours depending on urgency, and an overdue report becomes Escalated. Moving one to In progress sets a new deadline two days ahead; the "resolved on time" figure still uses the original one. A second report of the same issue within about 200 m is refused while the first is open.

## Project layout

| Path | Contents |
|---|---|
| `app.py` | Start file; picks the pages for each role |
| `civicsignal/` | Rules, database and permissions, with no interface code |
| `views/` | One file per page |
| `ui/` | Shared components, map, sign-in cookie and stylesheet |
| `api.py` | HTTP API for the mobile app |
| `mobile/` | The mobile app: screens in `src/app`, texts in `src/lib/strings.ts`, map page in `map/` |
| `tests/` | Run with `python -m unittest` after installing `requirements-api.txt` |
| `old-node-version/` | The earlier Node.js app, kept on this computer only. Safe to delete |

## Database

Locally, everything is in one SQLite file, `database.db`, created on first start with five fictional reports marked "Sample". To reset the local demo, stop the app and delete the file. It holds password hashes and photos, so git ignores it. Set `DATABASE_FILE` to use another path; it also overrides the Turso settings.

Online, the same tables live in Turso. `civicsignal/turso.py` talks to it over Turso's HTTP API, so no extra package is needed.

## Privacy

- The public sees the issue, place, exact map position and status. Descriptions and photos are limited to the sender and responsible staff.
- Photos are re-encoded on upload, which removes hidden data such as GPS position.
- Passwords are hashed with scrypt, and only hashes of sign-in tokens are stored.

## Before using this publicly

- Get authorization to use the state emblem, or remove it.
- Online, demo accounts are never created. For a local database that others can reach, set `CIVICSIGNAL_ENV=production` too.
- Serve over HTTPS, and limit repeated sign-in attempts on the website. The API already limits them, within one server process.
- Streamlit can only set the sign-in cookie from JavaScript, so it cannot be `HttpOnly`. Put the app behind a sign-in proxy or use Streamlit's OpenID Connect login for stronger protection.
- Blur or round the public map positions.
- The free OpenStreetMap tile server is for light use. Choose a tile provider for heavy traffic.

## Credits

Illustrations: original, made for this project. Map data: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors. App map library: Leaflet, BSD 2-Clause. Typeface: Public Sans, from Google Fonts. State emblem: from [tn.gov.in](https://www.tn.gov.in/), for reference only.
