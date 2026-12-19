#!/usr/bin/env python3
"""Change the admin password (prompts, so it never appears in your shell history).

    python3 backend/set_admin_password.py
Restart nothing: running servers pick the new password up immediately. Existing sessions are signed out.
"""
import getpass
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import server  # noqa: E402

pw = getpass.getpass("New admin password (min 8 characters): ")
if len(pw) < 8:
    sys.exit("Too short. Nothing changed.")
if pw != getpass.getpass("Repeat it: "):
    sys.exit("Passwords did not match. Nothing changed.")
server.init_db()
salt = secrets.token_bytes(16)
with server.db() as con:
    con.execute("UPDATE users SET salt=?, pw_hash=? WHERE email=?", (salt, server.hash_pw(pw, salt), server.ADMIN_EMAIL))
    con.execute("DELETE FROM sessions WHERE user_id=(SELECT id FROM users WHERE email=?)", (server.ADMIN_EMAIL,))
print(f"Admin password changed for {server.ADMIN_EMAIL}. Database: {server.DB_PATH}")
