#!/usr/bin/env python3
"""Prohori backend: serves the web app and a small JSON API backed by SQLite.

Standard library only. Run:  python3 backend/server.py   (then open http://localhost:8000)

API
  GET    /api/health            -> {"ok": true}
  POST   /api/signup            -> create a normal user account, returns a session token
  POST   /api/login             -> sign in (admin or user), returns a session token
  POST   /api/logout            -> end the session
  GET    /api/me                -> the signed-in user
  POST   /api/reports           -> anyone can submit a fraud report (no account needed)
  GET    /api/reports           -> admin only: list all reports
  PATCH  /api/reports/<ref>     -> admin only: set status (new | reviewing | resolved)
  POST   /api/scans             -> record a QR check made on the Scan page (public)
  GET    /api/qr                -> admin only: all QR scans and the phishing campaigns found in them
  GET    /api/console           -> admin only: cases, indicators, links and graphs, rebuilt from the data
  POST   /api/cases/<id>/decision -> admin only: record the analyst decision for a case
"""
import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import correlate  # noqa: E402
import qr  # noqa: E402

ROOT = Path(__file__).resolve().parent
APP_DIR = ROOT.parent / "Prohori-App"
DB_PATH = Path(os.environ.get("PROHORI_DB", ROOT / "prohori.db"))
ADMIN_EMAIL = "admin@gmail.com"
ADMIN_PASSWORD = os.environ.get("PROHORI_ADMIN_PASSWORD", "123456")
SESSION_DAYS = 7
MAX_BODY = 16 * 1024
PBKDF2_ROUNDS = 200_000
WHEN_OPTIONS = {"Today", "Yesterday", "Earlier this week", "Earlier"}
STATUSES = {"new", "added", "case", "dismissed"}   # new = waiting for triage
CASE_STATUSES = {"Requires analyst investigation", "Confirmed campaign", "False positive"}
SEED = json.loads((ROOT / "seed.json").read_text(encoding="utf-8"))
MERCHANTS = {m["merchant_id"]: m for m in SEED["registry"]}
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
MID_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
ACC_RE = re.compile(r"^[A-Za-z0-9_\- ]{1,40}$")


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def db():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def hash_pw(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ROUNDS).hex()


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with db() as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS users(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              name TEXT NOT NULL,
              email TEXT NOT NULL UNIQUE,
              salt BLOB NOT NULL,
              pw_hash TEXT NOT NULL,
              role TEXT NOT NULL DEFAULT 'user',
              created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS sessions(
              token_hash TEXT PRIMARY KEY,
              user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
              expires_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS reports(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              ref TEXT UNIQUE,
              merchant_id TEXT NOT NULL,
              account TEXT NOT NULL,
              amount TEXT NOT NULL DEFAULT '',
              occurred TEXT NOT NULL,
              type TEXT NOT NULL,
              note TEXT NOT NULL DEFAULT '',
              status TEXT NOT NULL DEFAULT 'new',
              reporter_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
              created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS scans(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              created_at TEXT NOT NULL,
              merchant_id TEXT NOT NULL DEFAULT '',
              qr_type TEXT NOT NULL,
              domain TEXT NOT NULL DEFAULT '',
              target TEXT NOT NULL DEFAULT '',
              score INTEGER NOT NULL,
              ml_prob REAL,
              verdict TEXT NOT NULL,
              reasons TEXT NOT NULL DEFAULT '[]',
              imitates TEXT NOT NULL DEFAULT '',
              hosting_ip TEXT NOT NULL DEFAULT '',
              payload TEXT NOT NULL DEFAULT '');
            CREATE TABLE IF NOT EXISTS decisions(
              anchor TEXT PRIMARY KEY,
              status TEXT NOT NULL,
              decided_by TEXT NOT NULL,
              decided_at TEXT NOT NULL);
            """
        )
        con.execute("UPDATE reports SET status='added' WHERE status IN ('reviewing','resolved')")  # old statuses
        if not con.execute("SELECT 1 FROM users WHERE email=?", (ADMIN_EMAIL,)).fetchone():
            salt = secrets.token_bytes(16)
            con.execute(
                "INSERT INTO users(name,email,salt,pw_hash,role,created_at) VALUES(?,?,?,?,?,?)",
                ("Admin", ADMIN_EMAIL, salt, hash_pw(ADMIN_PASSWORD, salt), "admin", now_iso()),
            )


def report_to_incident(r):
    """Every customer report becomes an incident the correlation engine can link into a case."""
    m = MERCHANTS.get(r["merchant_id"], {})
    mismatch = r["account"] != m.get("registered_account")
    when = r["created_at"][:16].replace("T", " ")
    kind = ("QR identity mismatch" if mismatch else
            "Payment failed but amount debited" if "failed" in r["type"].lower() else "Customer complaint")
    return {"incident_id": f"INC-{17 + r['id']:03d}", "reported_at": when, "timestamp": when,
            "incident_type": kind, "reported_by": "Customer complaint", "related_transaction": "",
            "merchant_id": r["merchant_id"], "beneficiary_account": r["account"],
            "qr_verdict": "MISMATCH" if mismatch else "VERIFIED", "amount": int(float(r["amount"] or 0)),
            "mismatch_reason": f"beneficiary {r['account']} != registered {m.get('registered_account', '?')}" if mismatch else "",
            "report_ref": r["ref"]}


TYPE_CATEGORY = [("pasted", correlate.CATEGORIES["qr_id"]), ("never got", correlate.CATEGORIES["beneficiary_account"]),
                 ("failed", "Failed payment, money taken")]


def console(con):
    """Rebuild everything the bank console shows from seed data + triaged customer reports + analyst decisions.

    Reports waiting for triage (status 'new') and dismissed ones never touch a case. An analyst adds a report to a
    case ('added') or opens it as its own case ('case'); only then does it count as an incident.
    """
    rows = con.execute("SELECT * FROM reports ORDER BY id").fetchall()
    used = [r for r in rows if r["status"] in ("added", "case")]
    inc_of = {r["ref"]: report_to_incident(r) for r in rows}
    incidents = SEED["incidents"] + [inc_of[r["ref"]] for r in used]
    force = {inc_of[r["ref"]]["incident_id"] for r in used if r["status"] == "case"}
    decisions = {r["anchor"]: r["status"] for r in con.execute("SELECT anchor,status FROM decisions")}
    out = correlate.build(SEED["registry"], SEED["transactions"], incidents, decisions, force)
    out["incidents"] = incidents
    cases = out["campaigns"]
    ref_of = {inc_of[r["ref"]]["incident_id"]: r for r in rows}
    for c in cases:  # a case opened from one report takes that report's category
        if c["category"] == "Single complaint":
            r = ref_of.get(c["incidents"][0])
            c["category"] = next((cat for k, cat in TYPE_CATEGORY if r and k in r["type"].lower()), "Other complaint")
    case_of = {x: c for c in cases for x in c["incidents"]}
    by_cat = {}
    for c in cases:
        by_cat.setdefault(c["category"], []).append(c)
    triage = {}
    for r in rows:
        mine = inc_of[r["ref"]]["incident_id"]
        same = [i for i in incidents if i["beneficiary_account"] == r["account"] and i["incident_id"] != mine]
        also = [o["ref"] for o in rows if o["ref"] != r["ref"] and o["account"] == r["account"] and o["status"] == "new"]
        hit = next((case_of[i["incident_id"]] for i in same if i["incident_id"] in case_of), None)
        own = case_of.get(mine)
        in_case = own or hit
        cat = (in_case["category"] if in_case else
               next((c for k, c in TYPE_CATEGORY if k in r["type"].lower()), "Other complaint"))
        cases_in = by_cat.get(cat, [])
        triage[r["ref"]] = {
            "category": cat, "category_cases": len(cases_in),
            "category_open": sum(1 for c in cases_in if c["status"] == "Requires analyst investigation"),
            "case_id": own["id"] if own else None,
            "match": ({"case_id": hit["id"], "case_status": hit["status"], "case_title": hit["category"]} if hit and not own else
                      {"case_id": None, "incidents": [i["incident_id"] for i in same]} if same and not own else None),
            "also": also}
    out["triage"] = triage
    return out


def qr_data(con):
    """All QR scans (demo history + scans made in the app) and the phishing campaigns found in them."""
    scans = list(SEED["qr_scans"])
    for r in con.execute("SELECT * FROM scans ORDER BY id"):
        m = MERCHANTS.get(r["merchant_id"], {})
        scans.append({"scan_id": f"QRS-{373 + r['id']:04d}", "timestamp": r["created_at"][:16].replace("T", " "),
                      "merchant_id": r["merchant_id"], "location": m.get("location", ""), "scanned_by": "Customer app",
                      "qr_type": r["qr_type"], "domain": r["domain"], "target": r["target"], "score": r["score"],
                      "ml_prob": r["ml_prob"], "verdict": r["verdict"], "reasons": json.loads(r["reasons"]),
                      "imitates": r["imitates"], "hosting_ip": r["hosting_ip"], "payload": r["payload"]})
    return {"scans": scans, "campaigns": qr.campaigns(scans, SEED["shorteners"])}


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status, self.message = status, message


_hits = {}
_hits_lock = threading.Lock()


def throttle(key, limit, window):
    """Tiny in-memory rate limiter: at most `limit` events per `window` seconds."""
    now = time.time()
    with _hits_lock:
        recent = [t for t in _hits.get(key, []) if now - t < window]
        if len(recent) >= limit:
            _hits[key] = recent
            raise ApiError(429, "Too many attempts. Please wait a minute and try again.")
        recent.append(now)
        _hits[key] = recent


def public_user(row):
    return {"name": row["name"], "email": row["email"], "role": row["role"]}


def report_json(r):
    return {
        "ref": r["ref"], "mid": r["merchant_id"], "acc": r["account"], "amt": r["amount"],
        "when": r["occurred"], "type": r["type"], "note": r["note"], "status": r["status"],
        "at": r["created_at"], "reporter": r["reporter"],
    }


def text(body, key, maxlen, required=False):
    v = body.get(key, "")
    v = v.strip() if isinstance(v, str) else ("" if v is None else str(v).strip())
    if required and not v:
        raise ApiError(400, f"Missing field: {key}")
    if len(v) > maxlen:
        raise ApiError(400, f"{key} is too long")
    return v


class Handler(SimpleHTTPRequestHandler):
    server_version = "Prohori"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(APP_DIR), **kwargs)

    # ---------- helpers ----------
    def send_json(self, status, obj):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise ApiError(400, "Bad request")
        if length > MAX_BODY:
            raise ApiError(413, "Request too large")
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            raise ApiError(400, "Invalid JSON")
        if not isinstance(body, dict):
            raise ApiError(400, "Invalid JSON")
        return body

    def token(self):
        h = self.headers.get("Authorization", "")
        return h[7:].strip() if h.startswith("Bearer ") else ""

    def current_user(self, con):
        tok = self.token()
        if not tok:
            return None
        th = hashlib.sha256(tok.encode()).hexdigest()
        row = con.execute(
            "SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires_at>?",
            (th, now_iso()),
        ).fetchone()
        return row

    def require_admin(self, con):
        u = self.current_user(con)
        if not u:
            raise ApiError(401, "Please sign in.")
        if u["role"] != "admin":
            raise ApiError(403, "Admins only.")
        return u

    def new_session(self, con, user_id):
        tok = secrets.token_urlsafe(32)
        exp = (datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        con.execute("DELETE FROM sessions WHERE expires_at<=?", (now_iso(),))
        con.execute("INSERT INTO sessions(token_hash,user_id,expires_at) VALUES(?,?,?)",
                    (hashlib.sha256(tok.encode()).hexdigest(), user_id, exp))
        return tok

    # ---------- routing ----------
    def api(self, method):
        path = self.path.split("?", 1)[0].rstrip("/")
        ip = self.client_address[0]
        try:
            if method == "GET" and path == "/api/health":
                return self.send_json(200, {"ok": True})
            with db() as con:
                if method == "GET" and path == "/api/me":
                    u = self.current_user(con)
                    if not u:
                        raise ApiError(401, "Not signed in.")
                    return self.send_json(200, {"user": public_user(u)})
                if method == "POST" and path == "/api/signup":
                    return self.signup(con, ip)
                if method == "POST" and path == "/api/login":
                    return self.login(con, ip)
                if method == "POST" and path == "/api/logout":
                    tok = self.token()
                    if tok:
                        con.execute("DELETE FROM sessions WHERE token_hash=?",
                                    (hashlib.sha256(tok.encode()).hexdigest(),))
                    return self.send_json(200, {"ok": True})
                if path == "/api/reports":
                    if method == "POST":
                        return self.create_report(con, ip)
                    if method == "GET":
                        self.require_admin(con)
                        rows = con.execute(
                            "SELECT r.*, u.email AS reporter FROM reports r LEFT JOIN users u ON u.id=r.reporter_id "
                            "ORDER BY r.id DESC LIMIT 500").fetchall()
                        return self.send_json(200, {"reports": [report_json(r) for r in rows]})
                if method == "POST" and path == "/api/scans":
                    return self.create_scan(con, ip)
                if method == "GET" and path == "/api/qr":
                    self.require_admin(con)
                    return self.send_json(200, qr_data(con))
                if method == "GET" and path == "/api/console":
                    self.require_admin(con)
                    out = console(con)
                    out.pop("anchors")
                    return self.send_json(200, out)
                m = re.fullmatch(r"/api/cases/(PRH-CAMP-\d{3,6})/decision", path)
                if m and method == "POST":
                    admin = self.require_admin(con)
                    status = self.read_json().get("status")
                    if status not in CASE_STATUSES:
                        raise ApiError(400, "Invalid status")
                    anchor = console(con)["anchors"].get(m.group(1))
                    if not anchor:
                        raise ApiError(404, "Case not found")
                    con.execute("INSERT INTO decisions(anchor,status,decided_by,decided_at) VALUES(?,?,?,?) "
                                "ON CONFLICT(anchor) DO UPDATE SET status=excluded.status, decided_by=excluded.decided_by, "
                                "decided_at=excluded.decided_at", (anchor, status, admin["email"], now_iso()))
                    return self.send_json(200, {"ok": True})
                m = re.fullmatch(r"/api/reports/(PRH-R-\d{1,10})", path)
                if m and method == "PATCH":
                    self.require_admin(con)
                    status = self.read_json().get("status")
                    if status not in STATUSES:
                        raise ApiError(400, "Invalid status")
                    cur = con.execute("UPDATE reports SET status=? WHERE ref=?", (status, m.group(1)))
                    if not cur.rowcount:
                        raise ApiError(404, "Report not found")
                    return self.send_json(200, {"ok": True, "ref": m.group(1), "status": status})
            raise ApiError(404, "Not found")
        except ApiError as e:
            self.send_json(e.status, {"error": e.message})
        except Exception as e:  # never leak internals
            self.log_error("API error: %r", e)
            self.send_json(500, {"error": "Server error"})

    def signup(self, con, ip):
        throttle(("signup", ip), 10, 60)
        b = self.read_json()
        name = text(b, "name", 80, True)
        email = text(b, "email", 120, True).lower()
        password = b.get("password", "")
        if not EMAIL_RE.match(email):
            raise ApiError(400, "Please enter a valid email address.")
        if not isinstance(password, str) or not 6 <= len(password) <= 200:
            raise ApiError(400, "Password must be at least 6 characters.")
        if con.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
            raise ApiError(409, "An account with this email already exists. Please sign in.")
        salt = secrets.token_bytes(16)
        cur = con.execute("INSERT INTO users(name,email,salt,pw_hash,role,created_at) VALUES(?,?,?,?,?,?)",
                          (name, email, salt, hash_pw(password, salt), "user", now_iso()))
        tok = self.new_session(con, cur.lastrowid)
        self.send_json(201, {"token": tok, "user": {"name": name, "email": email, "role": "user"}})

    def login(self, con, ip):
        b = self.read_json()
        email = text(b, "email", 120, True).lower()
        password = b.get("password", "")
        throttle(("login", ip, email), 8, 300)
        u = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        ok = isinstance(password, str) and u and hmac.compare_digest(hash_pw(password, u["salt"]), u["pw_hash"])
        if not ok:
            raise ApiError(401, "Wrong email or password.")
        self.send_json(200, {"token": self.new_session(con, u["id"]), "user": public_user(u)})

    def create_report(self, con, ip):
        throttle(("report", ip), 10, 60)
        b = self.read_json()
        mid = text(b, "mid", 32, True)
        acc = text(b, "acc", 40, True).upper()
        if not MID_RE.match(mid) or mid not in MERCHANTS or not ACC_RE.match(acc):
            raise ApiError(400, "Please check the shop and account number.")
        amt = text(b, "amt", 12)
        if amt and not re.fullmatch(r"\d{1,12}(\.\d{1,2})?", amt):
            raise ApiError(400, "Amount must be a number.")
        when = text(b, "when", 30) or "Earlier"
        if when not in WHEN_OPTIONS:
            raise ApiError(400, "Invalid value for when.")
        rtype = text(b, "type", 120, True)
        note = text(b, "note", 1000)
        user = self.current_user(con)
        cur = con.execute(
            "INSERT INTO reports(merchant_id,account,amount,occurred,type,note,reporter_id,created_at) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (mid, acc, amt, when, rtype, note, user["id"] if user else None, now_iso()))
        ref = f"PRH-R-{cur.lastrowid:06d}"
        con.execute("UPDATE reports SET ref=? WHERE id=?", (ref, cur.lastrowid))
        self.send_json(201, {"ok": True, "ref": ref})

    def create_scan(self, con, ip):
        """Record a QR check made on the Scan page. Payment QR are scored here against the registry;
        link scores come from the browser's phishing model."""
        throttle(("scan", ip), 60, 60)
        b = self.read_json()
        kind = b.get("qr_type")
        now = now_iso()
        if kind == "Payment":
            mid = text(b, "mid", 32, True)
            m = MERCHANTS.get(mid)
            if not m:
                raise ApiError(400, "Unknown shop.")
            acc, qid = text(b, "acc", 40, True).upper(), text(b, "qr", 40).upper()
            score, verdict, reasons = qr.payment_check(m, acc, qid, bool(b.get("crc_ok", True)))
            row = (now, mid, "Payment", "", acc, score, None, verdict, json.dumps(reasons), "", "", text(b, "payload", 600))
        elif kind == "Web link":
            payload, domain = text(b, "payload", 600, True), text(b, "domain", 120, True).lower()
            score = b.get("score")
            if not isinstance(score, int) or isinstance(score, bool) or not 0 <= score <= 100:
                raise ApiError(400, "Invalid score")
            verdict = b.get("verdict")
            if verdict not in ("Looks safe", "Suspicious", "Dangerous"):
                raise ApiError(400, "Invalid verdict")
            prob = b.get("ml_prob")
            prob = float(prob) if isinstance(prob, (int, float)) and not isinstance(prob, bool) and 0 <= prob <= 1 else None
            reasons = [str(x)[:200] for x in (b.get("reasons") if isinstance(b.get("reasons"), list) else [])[:8]]
            known = [dict(r) for r in con.execute("SELECT domain,payload,hosting_ip FROM scans WHERE hosting_ip!=''")]
            known += [{"domain": s["domain"], "payload": s["payload"], "hosting_ip": s["hosting_ip"]} for s in SEED["qr_scans"] if s["hosting_ip"]]
            hip = qr.known_ip(known, domain, payload, SEED["shorteners"])
            row = (now, "", "Web link", domain, domain, score, prob, verdict, json.dumps(reasons),
                   text(b, "imitates", 60), hip, payload)
        else:
            raise ApiError(400, "Unknown QR type")
        con.execute("INSERT INTO scans(created_at,merchant_id,qr_type,domain,target,score,ml_prob,verdict,reasons,"
                    "imitates,hosting_ip,payload) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", row)
        self.send_json(201, {"ok": True})

    def is_api(self):
        return self.path.split("?", 1)[0].startswith("/api/")

    def do_GET(self):
        self.api("GET") if self.is_api() else super().do_GET()

    def do_HEAD(self):
        if self.is_api():
            self.send_json(405, {"error": "Method not allowed"})
        else:
            super().do_HEAD()

    def do_POST(self):
        self.api("POST") if self.is_api() else self.send_json(404, {"error": "Not found"})

    def do_PATCH(self):
        self.api("PATCH") if self.is_api() else self.send_json(404, {"error": "Not found"})

    def end_headers(self):
        if not self.is_api():
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()


def main():
    ap = argparse.ArgumentParser(description="Prohori backend and web server")
    ap.add_argument("--host", default=os.environ.get("PROHORI_HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000)))
    a = ap.parse_args()
    init_db()
    srv = ThreadingHTTPServer((a.host, a.port), Handler)
    print(f"Prohori is running at http://localhost:{a.port}  (Ctrl+C to stop)")
    print(f"Database: {DB_PATH}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
