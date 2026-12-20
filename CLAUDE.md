# CivicSignal Replication Brief

This document is the handoff specification for recreating the **current runnable CivicSignal project** in another workspace with Claude. It records the implementation as it exists, not an imagined replacement. Read this before changing or rebuilding the app.

## 0. Current Build (overrides the sections below)

The project is now a **Python + Streamlit + SQLite** app. Sections 1 to 13 describe the original Node.js app and are kept as background: domain rules, privacy rules and the disclaimer still apply, but files, routes, the HTTP API and setup do not. The last Node version is in `old-node-version/`.

- Run: `python -m streamlit run app.py --server.address localhost`. Test: `python -m unittest`.
- Online: Streamlit Community Cloud with data in Turso. When `TURSO_DATABASE_URL` and `TURSO_AUTH_TOKEN` are set (environment or `.streamlit/secrets.toml`), `database.py` uses `civicsignal/turso.py`, an HTTP client with the sqlite3 methods the services use. With Turso, demo staff are never created; staff come from `ADMIN_*` / `OFFICER_*` settings. Never commit `secrets.toml`.
- `civicsignal/domain.py`: issues, departments, deadlines, roles, districts. `civicsignal/database.py`: schema and connections. `civicsignal/services.py`: every action and all permission checks. Pages must never query the database or decide access themselves.
- `app.py` chooses the pages for the signed-in role. `views/` has one file per page; `ui/` has shared components, the map, the session cookie and `style.css`.
- Mobile app for residents: `mobile/` (Expo SDK 58, TypeScript, Expo Router) talks to `api.py` (FastAPI), which uses the same services and database. Run `python api.py`, then `npx expo start` in `mobile/`. Check with `npx tsc --noEmit`. Read the SDK 58 docs before using an Expo API.
- App texts live in `mobile/src/lib/strings.ts` in English and Tamil. New `ServiceError`s that residents can meet need a `code` and a translation in `mobile/src/lib/api.ts`. `mobile/src/lib/domain.ts` mirrors `civicsignal/domain.py`.
- The app map is `mobile/map/index.html`, served by `api.py` at `/map` and shown in a WebView.
- Roles: residents report and confirm or reopen; officers (`department_officer`, `supervisor`) acknowledge, resolve or reject; admins manage staff on the Staff page and can override or reassign. Every step is stored in `reportEvents`.
- Website texts live in `ui/text.py` in six languages (en, ta, hi, te, ml, kn); issue, status and department names in `civicsignal/i18n.py`. `tests/test_text.py` checks every language is complete.
- Emails: `civicsignal/notify.py`, via Gmail with `EMAIL_ADDRESS` and `EMAIL_APP_PASSWORD`, sent on a background thread. No SMS: India requires paid DLT registration.
- Escape resident text with `esc()` in any `st.html` or map popup.
- Do not put a less-than sign in `ui/style.css`, even in a comment: Streamlit then drops the whole stylesheet.
- Do not use Docker for anything: running, testing, hosting or building.
- Design: surfaces are separated by tone and space, not outlines. No Google services except the web font; maps are OpenStreetMap through folium.

## 1. Replication Goal

Recreate a responsive Tamil Nadu civic-issue reporting website and its small Node.js API. Residents can report public works issues, attach a photo and real location, see public complaint status, and track a reference number. Staff roles have dashboards for reviewing requests and changing status.

The app is named **CivicSignal**. It is an independent demo/prototype, not a Government of Tamil Nadu service. Preserve the visible disclaimer. The official state emblem is present only as a referenced identity asset and must not be used to imply government operation or endorsement. If the replica is used publicly, confirm emblem-use authorization first.

### Non-negotiable behavior

- Keep the working public flow: issue selection, district, urgency, description, optional photo preview, required real location, server submission, complaint reference, and public status.
- Keep the public complaint board, tracking modal, sign-in/register modal, citizen request history, staff dashboards, and CSV export.
- Support these issue types end to end: `Pothole`, `Streetlight`, `Water Supply`, `Waste`, and `Drainage`.
- Route `Pothole` to Roads & Transport; `Streetlight` to Electrical Services; `Waste` to Sanitation & Waste; both `Water Supply` and `Drainage` to Water & Drainage.
- Use actual report coordinates for map markers. Never invent locations or place reports without coordinates on the map.
- Never expose uploaded resident photos in the public report API. Representative gallery images are separate from submitted evidence.
- Retain the representative issue photos, their credits, the Tamil Nadu context, and the visible independent-service disclaimer.
- Treat this file as an implementation guide, not authorization to copy secret values or personal data. Do not copy `.env`, `.env.local`, password hashes, or real user records to another system.

## 2. Source-of-Truth Rule

The runnable implementation is defined by `server.js`, `app.js`, `index.html`, the current CSS files, `database.js`, `sql/`, and `data.json`'s **shape**. If a detail here conflicts with running source, inspect the source and update this brief.

`ARCHITECTURE.md` is a separate architecture baseline for a broader future system. It proposes approval queues, more roles, a portal-selection root, taluk/panchayat/village entities, complaint timelines, feedback, and more API routes. Most of those features are **not implemented in the current app**. Do not silently substitute those planned flows for the current routes below. If the objective is to implement that future plan, treat it as a separate project phase and explicitly reconcile the route and data-model differences first.

## 3. Project Structure

```text
.
|-- index.html                    Single public/admin/department page shell
|-- app.js                        Browser behavior, API calls, maps, dashboards
|-- server.js                     Native Node HTTP API and static file server
|-- database.js                   Optional MySQL audit-log sink
|-- data.json                     Local JSON store and sample fixture
|-- styles.css                    Base design system and public page layout
|-- experience.css                Current responsive, emblem, gallery, focus styles
|-- public-portal.css             Public navigation and tracking-result styles
|-- district.css                  District selector styles
|-- map.css                       Map messages and info-window styles
|-- dashboard.css                 Auth and staff/citizen dashboard styles
|-- advanced-reporting.css        Admin analytics styles
|-- assets/
|   |-- tamil-nadu-emblem.png
|   |-- issue-road-potholes.jpg
|   |-- issue-broken-streetlight.jpg
|   `-- issue-water-leak.jpg
|-- sql/schema.sql                 MySQL 8 schema
|-- sql/seed.sql                   Roles, offices, categories, initial SLAs
|-- scripts/migrate-json-to-mysql.js
|-- README.md                      User setup, API overview, asset credits
|-- ARCHITECTURE.md                Future-state design baseline; not current runtime
|-- .env.example                   Environment placeholders only
|-- package.json
`-- package-lock.json
```

Do not copy `node_modules/` to another machine. Install dependencies from `package-lock.json`. The real `.env` is intentionally ignored and must be created locally from `.env.example` if needed. `data.json` contains demonstration records and a data-URL photo; for a clean replica, generate clean sample data with the same schema instead of copying private or unnecessary fixture contents.

## 4. Runtime and Setup

### Stack

- Node.js ES modules, version 18 or newer.
- Native `node:http` server; no Express or frontend framework.
- Browser code is vanilla HTML/CSS/JavaScript.
- Only npm runtime dependency is `mysql2` for optional MySQL audit logging and migration.
- Default port is `3000`; `PORT` overrides it.
- Google Maps JavaScript API and Geocoding API are optional external integrations.

### Commands

```sh
npm install
npm start
```

Development watcher:

```sh
npm run dev
```

Open `http://localhost:3000`. On Windows PowerShell systems where script execution blocks `npm.ps1`, run `npm.cmd start` or `npm.cmd run dev`.

There are no test, lint, or build scripts defined in `package.json`. At minimum, validate with:

```sh
node --check app.js
node --check server.js
npm start
```

Then request `/`, `/api/config`, `/api/districts`, `/api/reports`, and every local image under `/assets/`. Do not claim live Google Map functionality unless a restricted Maps key is configured and the browser flow is checked.

### Environment variables

| Variable | Required | Meaning |
|---|---:|---|
| `PORT` | No | HTTP port; defaults to `3000`. |
| `GOOGLE_MAPS_API_KEY` | No | Browser key for Maps JavaScript and Geocoding APIs. Leave blank for non-map/local preview mode. |
| `DB_HOST` | No | Enables optional MySQL connection when set with `DB_NAME` and `DB_USER`. |
| `DB_PORT` | No | MySQL port; defaults to `3306`. |
| `DB_NAME` | No | Database name; project default is `smart_grievance_db`. |
| `DB_USER` | No | MySQL application user. |
| `DB_PASSWORD` | No | MySQL password; never commit or paste into this file. |

For Maps, enable only the Google Maps JavaScript API and Geocoding API. Restrict the key by local/deployed website referrer and enabled APIs. The key is returned by `/api/config` to the browser, so it must be a browser key with suitable referrer restrictions, not a server credential.

For MySQL, configure an application user and `.env`, then run `npm run db:migrate`. MySQL is optional for the current app. Important: the current complaint/authentication runtime still reads and writes `data.json`; configuring MySQL does **not** make complaint reads/writes use MySQL. `database.js` only writes audit events to MySQL. The migration script copies JSON records into SQL tables but does not switch the API to SQL-backed storage.

## 5. Pages, Routes, and Access

The same `index.html` is served at `/`, `/public`, `/admin`, and `/department`. It is one conditional page shell, not separate portal bundles.

- `/` and `/public`: public report experience. The public route allows unauthenticated visitors and citizens. A signed-in non-citizen is denied there by the route guard.
- `/admin`: allowed to `admin` and `super_admin`; unauthenticated visitors redirect to `/?portal=admin&auth=required` and see the login modal.
- `/department`: allowed to `admin`, `super_admin`, `supervisor`, and `department_officer`; unauthenticated visitors redirect to the equivalent department login flow.
- Portal access failures for authenticated users return `403` JSON.
- Unknown static files return `404` JSON. Static requests are GET only.

### Current roles

- `citizen`: self-registers; may submit reports and see their own reports.
- `admin`: admin dashboard, summary, audit logs, status changes, CSV report.
- `department_officer`: department-scoped summary and reports.
- `supervisor`: department summary currently includes all departments.
- `super_admin`: UI treats as admin in places and route permits it, but several admin API handlers require the exact role `admin`.
- `approval_officer` and `view_only`: accepted by `/api/admin/login` but not permitted through the `/admin` static route and have no dedicated UI workflow.

The last two bullets describe current inconsistencies, not a recommended access-control design. A faithful rebuild should document them; a production rebuild should rationalize roles and enforce the same authorization policy in UI, route guard, and API.

### Demo accounts

README documents local demo credentials:

- Admin: `admin@civicsignal.local` / `Admin@123`.
- Department officer: `officer@civicsignal.local` / `Officer@123`; department is Roads & Transport Department.

These are development-only credentials. Do not use them in a public deployment. The JSON fixture may contain password hashes, not plaintext passwords. When generating a fresh fixture, hash passwords with Node `scrypt` and never put real credentials in source control.

## 6. User Interface Specification

### Main shell

The desktop shell has a centered maximum width of `1440px`, with horizontal padding. The header includes the official Tamil Nadu emblem, CivicSignal wordmark, an “Independent civic reporting · Tamil Nadu” qualifier, live service scope, district selector, and sign-in/register or signed-in controls. The footer states that this is not an official government portal and links to image credits and the official TN website.

Navigation links: Home, Report complaint, Public map, Track complaint (modal button), My complaints. The main page order is:

1. Hero with report CTA and live service pulse.
2. Clickable representative issue-photo gallery.
3. Report form beside the real map panel.
4. Hidden-until-authenticated citizen/staff dashboard and admin analytics.
5. Public service report table.

### Visual language

- Font families loaded from Google Fonts: Plus Jakarta Sans for interface/display text; DM Mono for metadata, status, and technical labels. Provide fallbacks if offline.
- Core colors in `styles.css`: ink `#17211f`, muted `#6d7772`, border `#dce4df`, paper `#f5f7f3`, white card `#fff`, coral `#f06f4f`, dark coral `#c84e35`, lime `#cde85b`, teal `#1e6d62`, amber `#e6a43b`, red `#e76651`, green `#4c9e79`.
- Editorial-but-operational mood: warm paper background, ink typography, coral calls to action, dark service-pulse panel, green/amber/red status signals, low-radius surfaces, subtle shadows, clean lines.
- Preserve the distinct color semantics for Attention, Progress, Escalated, and Resolved. Do not flatten all states into one hue.
- Responsive breakpoints are mainly `900px`, `700px`, and `600px`: hero/workspace stack; cards adapt to two then one column; the issue cards become compact horizontal rows on small screens; nav may scroll horizontally; table wraps with horizontal scrolling.
- Keep visible `:focus-visible` outlines and `prefers-reduced-motion` support. Keep the report card, gallery, and table content readable without hover.

### Issue gallery and popup messages

Three category cards show representative issue imagery, labels, descriptions, and a directional affordance:

- Roads: pothole/road damage (`Pothole`).
- Lighting: broken streetlight (`Streetlight`).
- Water: water supply/pipe leak (`Water Supply`).

Clicking a card sets the report selector, updates the routed department through the normal change handler, smoothly scrolls to the form, and shows a toast asking the user to add location and submit. The toast uses the existing `role="status"` live region, sits above the lower safe-area, has a lime accent, and auto-hides after 3.4 seconds. Other toasts report authentication, location, upload classification, errors, submission, and status changes.

The three displayed photos are illustrative, not evidence from local complaints. Preserve image alt text and show that distinction in the gallery. The user-selected photo is previewed locally and sent only with an authenticated report. The API strips the `image` field from public report output.

### Report form

Inputs and behavior:

- Photo: file input accepts `image/*`; Browse opens it; selected image previews locally. Filename heuristics classify `water|pipe|supply` as Water Supply, `light` as Streetlight, `waste|garbage` as Waste, `drain` as Drainage, otherwise Pothole. This is **filename classification**, not AI/computer vision.
- District: select populated from `/api/districts`; default `Namakkal`.
- Issue type: Pothole / road damage, Broken streetlight, Water supply issue, Garbage / waste buildup, Blocked drain / flooding.
- Urgency: Standard, High, Safety critical.
- Description: required short text.
- Location: browser geolocation button or click a point on the live Google map. Coordinates are required to submit. Reverse geocoding may provide the address.
- Department preview changes with issue type. Current static “98% match” is decorative, not a computed model score.
- Submit sends issue, district, urgency, description, coordinates, place/address, and photo data URL to `POST /api/reports`; on success it resets the form, refreshes the board, toasts the generated `CS-NNNN` reference, and scrolls to the board.
- If unauthenticated, report submission opens the sign-in flow after the API returns `401`.

### Map

Google Maps is configured at runtime from `/api/config`. With a valid key, initialize Google Maps, create a geocoder, center on the selected `<district>, Tamil Nadu, India`, constrain geocoding to India, and cache geocoded district bounds for the browser session. Map clicks set a selected marker and reverse-geocode the point. Browser location creates a distinct current-location marker and zooms in.

Only reports matching the selected district and containing finite coordinates become markers. Marker clicks show an info window with complaint ID, issue, status, department, location, and SLA. Empty districts show an empty-state message. If the key is absent or script/network loading fails, current code hides the map card; do not fabricate map markers to fill the space. The static road/water/marker markup in `index.html` is replaced when Google Maps loads and should not be mistaken for real report locations.

### Public board and tracking

- Public table columns: complaint reference/location, issue, routed department, reported time, SLA status, details affordance.
- Filters: district and report status (`All`, `Attention`, `Progress`, `Resolved`, `Escalated`).
- Public counters at the top include an open-count derived from loaded report status. Several other board metrics are currently hard-coded display values and must not be represented as live metrics without implementing them.
- Tracking modal accepts IDs matching `CS-<digits>`, calls `GET /api/complaints/track/:id`, and shows issue, district, status, department, location/address, and SLA.
- Public reports omit uploaded `image` but otherwise use `publicReport()` serialization. Preserve the intended privacy rule and avoid exposing private fields in a new implementation.

### Authentication and dashboards

- Sign-in/register modal has email and password; register adds full name. Password minimum is 8 characters.
- “Create account” creates a citizen; admin and department users are provisioned separately.
- Citizens see their private reports. Department officers see reports in their assigned department. Admin dashboard shows aggregate cards, the latest eight reports, status dropdowns, and advanced analytics. Supervisor behavior is implemented under department summary.
- Admin analytics can filter district/status/type and export the rendered table as `civicsignal-complaint-report.csv`.
- Admin status options are Attention, Progress, Escalated, Resolved.
- Dashboard sections are hidden until appropriate login or user action. Sign-out calls `/api/auth/logout`.

## 7. Domain Data and Rules

### Issue-to-department map

| Issue type | Department | Icon |
|---|---|---|
| `Pothole` | Roads & Transport Department | `⌁` |
| `Streetlight` | Electrical Services Department | `☼` |
| `Water Supply` | Water & Drainage Department | `≈` |
| `Waste` | Sanitation & Waste Department | `▤` |
| `Drainage` | Water & Drainage Department | `≈` |

Maintain the same map in `app.js` and `server.js`; backend validation/routing is authoritative.

### Urgency and status

- Standard: 24-hour due time and `Due in 24h` initial SLA label.
- High: 12-hour due time and `Due in 12h`.
- Safety critical: 4-hour due time and `Due in 4h`.
- New reports start at `Attention`.
- Admin status update may set `Attention`, `Progress`, `Escalated`, or `Resolved`.
- Progress currently sets label `2d left`; Escalated sets `SLA breached`; Resolved sets `Closed today`.
- When serializing any non-resolved report, `publicReport()` changes it to `Escalated` if its SLA text contains `Breach` or its `dueAt` is in the past.
- The duplicate check matches same district and issue type, requires coordinates, skips resolved records, and considers two points duplicates when the Euclidean difference of latitude/longitude is under `0.002` degrees. This is an approximate degree-space radius, not a true geodesic distance.

### Tamil Nadu district registry

The backend returns 38 districts and active default `Namakkal`:

`Ariyalur`, `Chengalpattu`, `Chennai`, `Coimbatore`, `Cuddalore`, `Dharmapuri`, `Dindigul`, `Erode`, `Kallakurichi`, `Kancheepuram`, `Karur`, `Krishnagiri`, `Madurai`, `Mayiladuthurai`, `Nagapattinam`, `Kanniyakumari`, `Namakkal`, `Perambalur`, `Pudukkottai`, `Ramanathapuram`, `Ranipet`, `Salem`, `Sivaganga`, `Tenkasi`, `Thanjavur`, `Theni`, `Thoothukudi`, `Tiruchirappalli`, `Tirunelveli`, `Tirupathur`, `Tiruppur`, `Tiruvallur`, `Tiruvannamalai`, `Tiruvarur`, `Vellore`, `Viluppuram`, `Virudhunagar`, `The Nilgiris`.

Default office is `Namakkal Panchayat Office`.

### JSON data shape

`data.json` top-level fields:

- `sequence`: next complaint sequence number.
- `reports`: complaint records.
- `users`: users and password hashes.
- `auditLogs`: append-style authentication and complaint events, capped at 5,000 entries by current code.

Complaint fields used by the app include `id`, `type`, `district`, `place`, `address`, `department`, `office`, `reported`, `status`, `sla`, `icon`, `description`, `latitude`, `longitude`, `dueAt`, `createdAt`, `updatedAt`, `userId`, and optional inline `image` data URL. Older fixtures may omit optional fields. `publicReport()` adds fallback district/office and omits the image.

User fields include `id`, `name`, `email`, `passwordHash`, `role`, optional `department`, and `office`. Never put plaintext passwords in JSON.

Audit event fields: generated `id`, ISO timestamp, `actorId`, `action`, `entityType`, `entityId`, and `metadata`. Current action examples include `auth.register`, `auth.login`, `admin.login`, `department.login`, `auth.logout`, `complaint.created`, and `complaint.status_changed`.

The checked-in fixture has a sequence around `1043`, five Namakkal reports, users for `admin` and `department_officer`, and audit entries. Do not copy its inline image or password hashes as required source material; create safe demonstration records with the same shape.

## 8. HTTP API Contract

All API responses are JSON with `Cache-Control: no-store`. The server reads request bodies up to 12 MiB. Current API route names use `/api/reports` for creation/list/status and `/api/complaints/track/...` for tracking; do not rename them to the future architecture document's `/api/complaints` contract during a faithful recreation.

| Method and path | Access | Behavior |
|---|---|---|
| `GET /api/config` | Public | `{ googleMapsApiKey, databaseReady }`. |
| `GET /api/districts` | Public | `{ districts, activeDistrict, pilotOffice }`. |
| `GET /api/me` | Public | Current safe user or `null`. |
| `POST /api/auth/register` | Public | Validate 2+ char name, email containing `@`, password 8+ chars; create citizen, audit, set 7-day cookie; `201`. Duplicate email is `409`. |
| `POST /api/auth/login` | Public | Email/password authentication; audit and issue session cookie. |
| `POST /api/admin/login` | Public | Login route recognizes admin, super_admin, approval_officer, view_only. |
| `POST /api/department/login` | Public | Login route recognizes department_officer and supervisor. |
| `POST /api/auth/logout` | Any | Clear in-memory session and cookie; record audit if authenticated. |
| `GET /api/reports?status=All&district=Namakkal` | Public | Filter public reports; returns `reports`, `total`, `allDistricts`. Missing filters behave like All. |
| `GET /api/complaints/track/CS-1043` | Public | Public complaint fields or `404`. Path accepts `CS-` followed by digits. |
| `GET /api/stats` | Public | `open`, `nearBreach`, `averageResolutionDays`, `resolvedWithinSla`. The last two are currently fixed at `4` and `86`, not computed. |
| `POST /api/reports` | Authenticated | Validate supported type, description, finite coordinates, district; duplicate check; assign ID/department/office/SLA; persist JSON and audit. `401` if unauthenticated, `400` invalid, `409` duplicate, `201` success. |
| `PATCH /api/reports/:id/status` | Exact role `admin` | Update status/SLA and audit. Unknown ID or status gives `400`; current implementation does not allow super_admin here. |
| `GET /api/my-reports` | Authenticated | Reports with the current user's `userId`. |
| `GET /api/admin/summary` | Exact role `admin` | Publicized reports, escalated count, citizen count, offices. |
| `GET /api/admin/audit-logs` | Exact role `admin` | Latest 200 logs in reverse order plus database-ready flag. |
| `GET /api/department/summary` | admin, super_admin, supervisor, department_officer | Officer is filtered to own department; other listed roles see all. Returns reports, assigned, acknowledged, breached counts. |

For new reports, request JSON fields are `type`, `district`, `urgency`, `description`, `latitude`, `longitude`, `place`/`address`, and optional `image`. The frontend sends an inline data URL when a photo is selected. The backend requires authentication and coordinates; it does not derive coordinates from address text.

## 9. Authentication, Privacy, and Security Boundaries

- Passwords use Node `scryptSync` with a random 16-byte salt and a 64-byte derived hash; stored format is `salt:hexHash`. Verification uses `timingSafeEqual`.
- Sessions are random 32-byte IDs held in an in-memory `Map`, with cookie `HttpOnly`, `SameSite=Lax`, path `/`, seven-day max age. Restarting the process invalidates sessions. Current cookie omits `Secure`, appropriate only for the documented local HTTP setup; set secure cookies behind HTTPS in deployment.
- User responses are serialized through `safeUser()` and omit password hash.
- Public report serialization strips `image`. The current public serializer otherwise forwards the remaining report fields; a new implementation should explicitly whitelist public fields and not leak internal `userId` or private descriptions unless intended.
- The static portal route guard and API role requirements are not fully consistent (see role notes); reproduce only for compatibility, or fix consistently as a separate security improvement.
- Current JSON store is a simple whole-file read/write and is not safe for concurrent multi-process writes. Use a proper DB-backed repository before production scale.
- Request body cap is 12 MiB, but uploaded files are base64 data URLs and can grow significantly. Add size/type validation and durable private object storage before production.
- Render untrusted values with text APIs or HTML escaping. Existing dashboard/tracking/map paths have some escaping; table rendering should be reviewed before production.
- Do not publish raw home coordinates, personal data, unredacted photos, or internal user IDs on a public map. The current map uses complaint coordinates and current API serializes them; anonymization is a production requirement.
- No CSRF token is implemented; SameSite=Lax is the only cookie CSRF mitigation. Add CSRF/origin protection and rate limiting before exposing the service publicly.

## 10. Persistence and Migration

### Current runtime

`server.js` reads `data.json` for each API call, ensures demo admin/officer records exist, and writes JSON to disk. `recordAudit()` persists to JSON and calls `database.js` to additionally write to MySQL when connected. Complaint and user mutations remain JSON-backed.

`database.js` creates a MySQL pool only if `DB_HOST`, `DB_NAME`, and `DB_USER` are set. It creates the `audit_logs` table if needed, exposes readiness state, and attempts audit inserts without failing the request if an audit insert fails.

### SQL model

`sql/schema.sql` creates `smart_grievance_db` and defines:

- Identity/access: `users`, `roles`, `user_roles`.
- Routing/config: `departments`, `complaint_categories`, `complaint_subcategories`, `sla_rules`.
- Complaint lifecycle: `complaints`, `complaint_images`, `complaint_status_history`, `admin_reviews`, `department_assignments`, `escalations`, `resolution_records`, `citizen_feedback`.
- Operations: `notifications`, `audit_logs`.

Schema includes foreign keys, indexes for complaint district/status, status-history complaint lookup, and audit date/entity lookup. The live API does not currently query these tables for complaints. `sql/seed.sql` seeds seven roles, Namakkal office/department entries, category names, and standard SLA rows (warning at 8 hours; category-dependent resolution hours).

The migration script applies schema and seed, inserts roles, departments derived from report data, users, complaints, one imported status-history row per report, generic image references for legacy inline images, and audit logs. It wraps JSON data inserts in a transaction. The schema/seed currently hardcode `smart_grievance_db` while the script also uses `DB_NAME`; keep those names aligned when recreating.

## 11. Visual Asset Sources and Licenses

Preserve these filenames or update all corresponding HTML/README paths together:

- `assets/tamil-nadu-emblem.png`: official mark fetched from `https://www.tn.gov.in/sites/default/Tamil_Nadu_emb.png`. The government site owns/maintains its content; only use where authorized. The independent-project disclaimer must remain visible.
- `assets/issue-road-potholes.jpg`: [A Road filled with potholes](https://commons.wikimedia.org/wiki/File:A_Road_filled_with_potholes.jpg), Adakaibe, CC BY-SA 4.0.
- `assets/issue-broken-streetlight.jpg`: [Broken lamppost on A899 Livingston Road](https://commons.wikimedia.org/wiki/File:Broken_lamppost_-_streetlight_collision_on_A899_Livingston_Road_-_geograph.org.uk_-_990599.jpg), Simon Johnston, CC BY-SA 2.0.
- `assets/issue-water-leak.jpg`: [Leak in rusted pipe](https://commons.wikimedia.org/wiki/File:Leak_in_rusted_pipe_side_view.jpg), Shamrock Lee, CC BY 4.0.

The photos are representative reference images and are not Tamil Nadu complaint evidence. Keep their attribution/license details in `README.md` and this file. Do not substitute unrelated images while preserving misleading alt text.

## 12. Replication Checklist for Claude

Use this order when rebuilding in a clean workspace:

1. Create the source tree described above, Node ES-module package, `.gitignore`, and environment example. Never copy secrets from the source machine.
2. Implement the native HTTP server and JSON repository with the routes and contracts in Sections 5, 7, and 8. Keep every supported issue type in the UI and backend routing map.
3. Implement safe password hashing, login/register/logout, in-memory local sessions, portal authorization, and role-aware views. Add tests for authorization mismatches and resolve them explicitly rather than accidentally.
4. Build the single-page public UI and report workflow, with real location required, private upload preview, department preview, live API loading, status filters, tracking modal, and responsive states.
5. Add the Google Maps integration behind optional restricted-key configuration. When no key is present, display an honest unavailable state or hide the map; never synthesize real report locations.
6. Add the admin and department dashboards, status mutation, filters, and CSV export, then verify the exact role policy.
7. Add SQL schema, seed, optional audit sink, and JSON migration. Clearly state whether the runtime is JSON-backed or SQL-backed; do not imply SQL is authoritative until every relevant repository operation uses it.
8. Add local image assets, alt text, image credits, and the visible independent-government disclaimer. Keep the emblem authorization note.
9. Run syntax checks and start the app. Test public access, citizen registration, report validation without location, a successful report with location, duplicate detection, public tracking, role-specific dashboards, status change, CSV export, and map behavior with and without a valid Maps key.
10. Compare the final directory and acceptance criteria below. Report any intentionally deferred behavior rather than claiming completion.

### Acceptance criteria

- `npm start` starts on port 3000 by default; `/` serves the page.
- `/api/districts` returns 38 districts and active district Namakkal.
- All five issue types have a department mapping and Water Supply can be selected, submitted, listed, and filtered.
- Report submission cannot succeed without authentication, non-empty description, and real finite coordinates.
- User photo is previewed locally, stored on submission as currently designed, and omitted from public report JSON.
- New complaint is assigned a `CS-` reference, department, office, status, and urgency-based due time.
- Public board, complaint tracking, citizen dashboard, admin dashboard, department dashboard, and admin CSV export are available under their current role constraints.
- Map markers are only rendered for reports with coordinates in the selected district; absent Google key never creates fake markers.
- State emblem has a visible independent-service disclaimer, all local image URLs resolve, and all image credits are present.
- MySQL setup documentation does not claim that runtime complaint storage is SQL-backed when it is still JSON-backed.
- No real `.env`, password hashes, or private user data are included in the replica handoff.

## 13. Known Current Limitations to Preserve or Deliberately Fix

- MySQL is optional and is an audit sink/migration target only; the app's primary runtime data store remains `data.json`.
- Session map is in memory; no session persistence or refresh rotation.
- The map requires a Google key and network access. The current failure helper hides the map card rather than presenting its passed-in error message.
- Dashboard summary metrics `averageResolutionDays=4` and `resolvedWithinSla=86` are hard-coded in `/api/stats`; top-board summary values also include fixed sample-like numbers. Do not label these as measured/live unless you compute them from stored timestamps.
- Role authorization differs between portal access, login endpoints, and admin API guards; see Section 5.
- Public board/report rendering should be audited for HTML injection and public-data minimization before production.
- No automated test framework, deployment manifests, Docker setup, localization, Tamil UI strings, notifications delivery, AI classification, or real analytics pipeline is included in this repository.
- `ARCHITECTURE.md` describes a potential future public/admin portal split and richer lifecycle, but those are not current behavior.
