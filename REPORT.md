# Prohori — Project Report

**Project:** Prohori, a Bangla QR fraud-detection progressive web app (original by Tahscene)
**Branch:** `feature/admin-auth` (commits `a5179b9`, `b572946`), pushed to `Tahscene/Prohori`
**Report date:** 2026-12-13

---

## 1. Summary

Prohori helps people in Bangladesh check a QR code before they pay. It also gives a bank or fraud team a console for reviewing what customers report.

The repository started as a static, single-file web app. Every screen read from one embedded demo dataset, and nothing was stored.

This work turned it into a working system:

- **Sign-in and roles.** Anyone can scan and report without an account. Only the admin can see the dashboard.
- **A backend.** It stores reports and scans, and computes fraud cases and QR intelligence from live data.
- **A triage workflow.** The admin reviews each customer report one at a time, and decisions on cases are recorded.
- **Fallback.** If no backend is reachable, such as on GitHub Pages, the app falls back to its original browser-only behaviour.

## 2. What the app does

**Customer side (no login)**
- Scan a QR code with the camera, or paste a link or payload.
- Payment QR codes (merchant QR) are checked against a merchant registry. The check covers the account, the QR ID and the CRC checksum.
- Web links are scored by an in-browser model.
- The result is shown in Bangla.
- Submit a report. The backend checks that the merchant exists.

**Admin side (`admin@gmail.com` by default)**
- **Overview:** counts, plus a "Needs your attention" list of open cases only.
- **Fraud cases:** tabs for open, high-risk, confirmed, false positive and all, each with a live count.
  - A case can be marked needs review, confirmed fraud or not fraud.
  - Decided cases leave the review queue and can be reopened.
- **Customer reports:** a triage inbox. Each new report shows its category and how many cases already exist in that category. The admin acts on each one individually:
  - add to an existing case
  - open a new case
  - dismiss
- **QR intelligence:** live scan feed, phishing campaigns and payment-QR risk, built from scans made in the app.
- **Search and map:** over the same live data.

## 3. Architecture

| Layer | Technology | Files |
|---|---|---|
| Frontend | Single-file PWA (hash routing, template-literal views, localStorage helper), service worker, manifest | `Prohori-App/index.html` (1,183 lines), `sw.js` |
| API | Python 3 standard library only (`http.server`, `sqlite3`) | `backend/server.py` (517 lines) |
| Correlation engine | Pure Python | `backend/correlate.py` (359 lines) |
| QR intelligence | Pure Python | `backend/qr.py` (67 lines) |
| Data | SQLite database (users, sessions, reports, scans, decisions) plus a seed file | `backend/seed.json`, `prohori.db` (git-ignored) |

There are no third-party dependencies. The command `python3 backend/server.py` is enough to run it.

**Dual mode.** On load the client calls `GET /api/health`. If the call succeeds, it uses the server and polls every 10 seconds. If it fails, it uses localStorage with the embedded demo data.

### API

| Endpoint | Access | Purpose |
|---|---|---|
| `GET /api/health` | public | Detect backend mode |
| `POST /api/signup`, `/login`, `/logout`, `GET /api/me` | public / session | Accounts and sessions |
| `POST /api/reports` | public | Submit a customer report |
| `GET /api/reports`, `PATCH /api/reports/<ref>` | admin | Inbox and triage (new, added, case, dismissed) |
| `GET /api/console` | admin | Cases, indicators, links, graphs, triage data |
| `POST /api/cases/<id>/decision` | admin | Record a case decision |
| `POST /api/scans` | public | Log a scan |
| `GET /api/qr` | admin | QR intelligence |

## 4. How fraud cases are built

Fraud cases are computed rather than stored.

1. **Incidents** come from the seed data plus any customer report the admin has added or sent to a new case.
2. **Links.** Incidents are linked when they share a beneficiary account, device, IP address or QR ID. Shared infrastructure IPs seen by 3 or more normal-traffic shops are ignored.
3. **Cases** are the connected groups of incidents. They are numbered `PRH-CAMP-###` by their earliest incident.
4. **Score.** The risk score is the sum of five factors:

   | Factor | Points |
   |---|---|
   | Multiple incidents | 30 or 20 |
   | Shared beneficiary | 25 |
   | QR mismatch | up to 20 |
   | Recent activity | 15, 7.5 or 0 |
   | Device or IP overlap | 10 |

   Risk is High at 70 or more and Medium at 40 or more. Each case also gets a confidence level, recommendations, evidence and a Markdown report.
5. **Decisions** are stored against the case's earliest incident, so they survive when new incidents join the case.

I checked this engine against the original static data. It reproduces that data exactly.

**QR intelligence.** A phishing campaign is a group of 2 or more dangerous web-link scans (score 60 or more) that share a hosting IP. Campaigns are named `PRH-QC-###`. Payment QR codes are scored against the registry:

| Finding | Score |
|---|---|
| Wrong account | 90 |
| Bad CRC | 80 |
| Wrong QR ID | 40 |
| Safe | 0 |

## 5. Security

**Implemented**
- PBKDF2-SHA256 password hashing.
- Bearer sessions stored hashed.
- Admin-only routes enforced on the server, not only in the UI.
- In-memory rate limiting.
- Static serving protected against path traversal.
- Default bind to `127.0.0.1`.
- `backend/set_admin_password.py` changes the admin password without a restart.

**Known risks**
- **Default admin.** `admin@gmail.com` / `123456` is created on first run and is public in the README. Anyone who can reach a shared or tunnelled server can sign in. Change it before sharing, with `set_admin_password.py` or the `PROHORI_ADMIN_PASSWORD` environment variable.
- **GitHub Pages mode.** The admin check runs in the browser and the password is in the page source. It deters casual visitors only.
- **Public endpoints.** Reports and scans are open by design, so they can be spammed. Rate limiting is per process and in memory.
- **Single process and SQLite.** This suits a demo or small deployment. It is not built for heavy traffic.

## 6. Testing

- I compared the correlation engine and QR engine against the original static data, and fixed every difference.
- I tested the API with curl: auth, reports, triage, decisions, scans.
- I ran end-to-end browser tests in headless Chrome against temporary copies of the app.
- There is no automated test suite in the repository.

## 7. Running and deploying

- **Locally:** `python3 backend/server.py` (or `Start Prohori.bat` or `start-prohori.sh`), then open `http://localhost:8000`.
- **On a phone:**
  - Use a tunnel such as ngrok, because the camera needs HTTPS.
  - Alternatively, use `adb reverse` for USB testing.
  - Install as a PWA.
- **GitHub Pages:** serves static files only, so the live site shows the browser-only mode, not the backend.
- **Always-on hosting:** needs a host with a persistent disk (Fly.io, a VPS or Render), or a move to PostgreSQL.
- **Native app:** a Flutter APK would need an HTTPS backend it can reach.

## 8. Known gaps and next steps

1. **Default admin password.** Generate a random password on first run and print it once.
2. **"Known account" tag.** It still appears on the dashboard's Customer reports card. Remove it, or show it only for reports that don't match a known account.
3. **Customer-only mode.** A scan-and-report app with no dashboard.
4. **Mobile app.** A Flutter app with an offline report queue and a server-side link-scoring endpoint (`POST /api/check`).
5. **Reopening decided cases.** Decide whether a new matching report should reopen a closed case automatically.
6. **Deployment files.** Add a Dockerfile or host config for always-on hosting.
7. **Automated tests.** Add tests for the correlation engine and API.
8. **Pull request.** Open one from `feature/admin-auth` into `main`: https://github.com/Tahscene/Prohori/pull/new/feature/admin-auth

## 9. Repository layout

```
prohori/
├── Prohori-App/        PWA (index.html, sw.js, manifest, icons, launch scripts)
├── backend/            server.py, correlate.py, qr.py, seed.json,
│                       set_admin_password.py, .gitignore
├── README.md           overview and run instructions
├── REPORT.md           this report
└── *.png               demo QR codes and screenshots
```
