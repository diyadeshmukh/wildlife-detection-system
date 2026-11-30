"""Reset a LOCAL SQLite account from the owner-controlled Windows terminal.

Run from project root:  python -m backend.reset_local_password
Only works on this laptop's SQLite DB. Never expose this command as a web API.
"""
from __future__ import annotations

import hashlib
import secrets
from getpass import getpass

from .auth import _connection, _hash_password, initialize_database


def main():
    initialize_database()
    email = input("Email of LOCAL account to reset: ").strip().lower()
    with _connection() as con:
        row = con.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
    if row is None:
        print("No local account found for that email. Register a new account on this laptop.")
        return
    password = getpass("New password (at least 10 characters): ")
    confirmation = getpass("Confirm new password: ")
    if len(password) < 10 or len(password) > 128 or password != confirmation:
        print("Passwords must match and contain 10–128 characters. No change was made.")
        return
    new_hash = _hash_password(password)
    code = secrets.token_urlsafe(24)
    code_hash = hashlib.sha256(code.encode("utf-8")).hexdigest()
    with _connection() as con:
        con.execute("UPDATE users SET password_hash=?, recovery_hash=? WHERE id=?",
                    (new_hash, code_hash, row["id"]))
        con.execute("DELETE FROM sessions WHERE user_id=?", (row["id"],))
    print("\nPassword updated for this laptop. Existing sessions were signed out.")
    print("SAVE THIS NEW RECOVERY CODE IN A PRIVATE PLACE (shown only once):")
    print(code)
    print("Never share this code or commit it to GitHub.")


if __name__ == "__main__":
    main()
