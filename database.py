"""SQLite setup and data access for CAMPUSOS.

The database file is created next to this module by default. For deployment,
set the CAMPUSOS_DB environment variable to choose another writable location.
Demo passwords are intentionally simple and are suitable only for an MVP.
"""

from __future__ import annotations

import hashlib
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Iterator


DB_PATH = Path(os.getenv("CAMPUSOS_DB", Path(__file__).with_name("campusos.db")))


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Yield a configured SQLite connection and always close it."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db() -> None:
    """Create tables and insert the demo data once, safely on every startup."""
    with get_connection() as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('Student', 'Admin/Faculty')),
                department TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                cgpa REAL CHECK (cgpa IS NULL OR (cgpa >= 0 AND cgpa <= 4)),
                attendance_pct REAL CHECK (attendance_pct IS NULL OR (attendance_pct >= 0 AND attendance_pct <= 100)),
                dues_status TEXT NOT NULL DEFAULT 'Clear' CHECK (dues_status IN ('Clear', 'Outstanding')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS document_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                document_type TEXT NOT NULL CHECK (document_type IN ('Character Certificate', 'Bonafide Certificate', 'Transcript Request', 'Fee Installment', 'Event NOC')),
                purpose TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'Approved', 'Rejected')),
                eligibility_score REAL NOT NULL CHECK (eligibility_score >= 0 AND eligibility_score <= 100),
                verification_hash TEXT NOT NULL UNIQUE,
                requested_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                reviewed_by INTEGER REFERENCES users(id),
                reviewed_at TEXT,
                review_note TEXT
            );

            CREATE TABLE IF NOT EXISTS resource_bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                resource_name TEXT NOT NULL,
                resource_type TEXT NOT NULL CHECK (resource_type IN ('Classroom', 'Lab', 'Auditorium')),
                booking_date TEXT NOT NULL,
                time_slot TEXT NOT NULL,
                purpose TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Confirmed' CHECK (status IN ('Confirmed', 'Cancelled')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (resource_name, booking_date, time_slot)
            );

            CREATE INDEX IF NOT EXISTS idx_docs_user ON document_requests(user_id);
            CREATE INDEX IF NOT EXISTS idx_bookings_date ON resource_bookings(booking_date, resource_name);
            """
        )

        # Upgrade databases created by the earlier MVP schema, whose CHECK
        # constraint did not yet include Fee Installment and Event NOC.
        schema_row = con.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'document_requests'"
        ).fetchone()
        if schema_row and "Fee Installment" not in schema_row["sql"]:
            con.execute("PRAGMA foreign_keys = OFF")
            con.executescript(
                """
                CREATE TABLE document_requests_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    document_type TEXT NOT NULL CHECK (document_type IN ('Character Certificate', 'Bonafide Certificate', 'Transcript Request', 'Fee Installment', 'Event NOC')),
                    purpose TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'Approved', 'Rejected')),
                    eligibility_score REAL NOT NULL CHECK (eligibility_score >= 0 AND eligibility_score <= 100),
                    verification_hash TEXT NOT NULL UNIQUE,
                    requested_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    reviewed_by INTEGER REFERENCES users(id),
                    reviewed_at TEXT,
                    review_note TEXT
                );
                INSERT INTO document_requests_new
                    (id, user_id, document_type, purpose, status, eligibility_score, verification_hash, requested_at, reviewed_by, reviewed_at, review_note)
                SELECT id, user_id, document_type, purpose, status, eligibility_score, verification_hash, requested_at, reviewed_by, reviewed_at, review_note
                FROM document_requests;
                DROP TABLE document_requests;
                ALTER TABLE document_requests_new RENAME TO document_requests;
                CREATE INDEX IF NOT EXISTS idx_docs_user ON document_requests(user_id);
                """
            )
            con.execute("PRAGMA foreign_keys = ON")

        # These demo accounts are for the competition evaluator. Change these
        # credentials before using the app with real university data.
        con.executemany(
            """INSERT OR IGNORE INTO users
               (username, password, full_name, role, department, email, cgpa, attendance_pct, dues_status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                ("student", "student123", "Ayesha Khan", "Student", "Computer Science", "ayesha.khan@student.comsats.edu.pk", 3.62, 88.0, "Clear"),
                ("student2", "student123", "Hamza Ali", "Student", "Electrical Engineering", "hamza.ali@student.comsats.edu.pk", 2.41, 71.5, "Outstanding"),
                ("faculty", "admin123", "Dr. Sana Ahmed", "Admin/Faculty", "Computer Science", "sana.ahmed@comsats.edu.pk", None, None, "Clear"),
            ],
        )
        user_ids = {row["username"]: row["id"] for row in con.execute("SELECT id, username FROM users")}

        if con.execute("SELECT COUNT(*) FROM document_requests").fetchone()[0] == 0:
            docs = [
                (user_ids["student"], "Bonafide Certificate", "Scholarship application", "Approved", 96.0, _new_hash(), user_ids["faculty"], "Eligible; student record is clear."),
                (user_ids["student"], "Transcript Request", "Graduate program application", "Pending", 91.0, _new_hash(), None, None),
                (user_ids["student2"], "Character Certificate", "Internship application", "Pending", 42.0, _new_hash(), None, None),
            ]
            con.executemany(
                """INSERT INTO document_requests
                   (user_id, document_type, purpose, status, eligibility_score, verification_hash, reviewed_by, review_note)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                docs,
            )

        if con.execute("SELECT COUNT(*) FROM resource_bookings").fetchone()[0] == 0:
            con.executemany(
                """INSERT OR IGNORE INTO resource_bookings
                   (user_id, resource_name, resource_type, booking_date, time_slot, purpose)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                [
                    (user_ids["faculty"], "CS Lab 1", "Lab", date.today().isoformat(), "09:00-10:00", "AI project demonstration"),
                    (user_ids["student"], "Seminar Hall", "Auditorium", date.today().isoformat(), "11:00-12:00", "Society planning meeting"),
                ],
            )


def _new_hash() -> str:
    """Return a unique, unguessable verification token stored as a SHA-256 digest."""
    return hashlib.sha256(secrets.token_bytes(32)).hexdigest()


def get_user(username: str, password: str, role: str | None = None) -> dict | None:
    """Return a matching user record, or None when credentials do not match."""
    query = "SELECT * FROM users WHERE LOWER(username) = LOWER(?) AND password = ?"
    params: tuple = (username.strip(), password)
    if role:
        query += " AND role = ?"
        params += (role,)
    with get_connection() as con:
        row = con.execute(query, params).fetchone()
        return dict(row) if row else None


def create_user(
    username: str,
    password: str,
    full_name: str,
    role: str,
    department: str,
    email: str,
    cgpa: float | None = None,
    attendance_pct: float | None = None,
    dues_status: str = "Clear",
) -> dict:
    """Register a new Student or Admin/Faculty account and return the created user."""
    clean_username = username.strip().lower()
    clean_name = " ".join(full_name.split()).strip()
    clean_dept = " ".join(department.split()).strip()
    clean_email = email.strip().lower()

    if not clean_username or len(clean_username) < 3:
        raise ValueError("Username must be at least 3 characters.")
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")
    if not clean_name:
        raise ValueError("Full name is required.")
    if role not in {"Student", "Admin/Faculty"}:
        raise ValueError("Invalid role selected.")
    if not clean_dept:
        raise ValueError("Department is required.")
    if "@" not in clean_email or "." not in clean_email.split("@")[-1]:
        raise ValueError("Please enter a valid email address.")
    if dues_status not in {"Clear", "Outstanding"}:
        raise ValueError("Invalid dues status.")

    if role == "Student":
        if cgpa is None or not (0.0 <= cgpa <= 4.0):
            raise ValueError("CGPA must be between 0.00 and 4.00.")
        if attendance_pct is None or not (0.0 <= attendance_pct <= 100.0):
            raise ValueError("Attendance must be between 0 and 100.")
    else:
        cgpa = None
        attendance_pct = None
        dues_status = "Clear"

    with get_connection() as con:
        try:
            cursor = con.execute(
                """INSERT INTO users
                   (username, password, full_name, role, department, email, cgpa, attendance_pct, dues_status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    clean_username,
                    password,
                    clean_name,
                    role,
                    clean_dept,
                    clean_email,
                    cgpa,
                    attendance_pct,
                    dues_status,
                ),
            )
        except sqlite3.IntegrityError as exc:
            msg = str(exc).lower()
            if "username" in msg:
                raise ValueError("That username is already taken.") from exc
            if "email" in msg:
                raise ValueError("That email address is already registered.") from exc
            raise ValueError("An account with those details already exists.") from exc

        row = con.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict(row)


def calculate_eligibility(cgpa: float | None, attendance_pct: float | None, dues_status: str) -> float:
    """Simple explainable MVP score; this is a rule-based score, not an AI model."""
    cgpa_score = max(0.0, min(100.0, (cgpa or 0.0) / 4.0 * 100.0))
    attendance_score = max(0.0, min(100.0, attendance_pct or 0.0))
    dues_score = 100.0 if dues_status == "Clear" else 0.0
    return round(0.45 * cgpa_score + 0.35 * attendance_score + 0.20 * dues_score, 1)


def create_document_request(user_id: int, document_type: str, purpose: str) -> dict:
    """Create a request and return its ID, score, and verification hash."""
    if document_type not in {"Character Certificate", "Bonafide Certificate", "Transcript Request", "Fee Installment", "Event NOC"}:
        raise ValueError("Unsupported document type.")
    if not purpose.strip():
        raise ValueError("Please provide a purpose for the request.")
    with get_connection() as con:
        user = con.execute("SELECT cgpa, attendance_pct, dues_status FROM users WHERE id = ? AND role = 'Student'", (user_id,)).fetchone()
        if not user:
            raise ValueError("Student account was not found.")
        score = calculate_eligibility(user["cgpa"], user["attendance_pct"], user["dues_status"])
        token = _new_hash()
        cursor = con.execute(
            "INSERT INTO document_requests (user_id, document_type, purpose, eligibility_score, verification_hash) VALUES (?, ?, ?, ?, ?)",
            (user_id, document_type, purpose.strip(), score, token),
        )
        return {"id": cursor.lastrowid, "eligibility_score": score, "verification_hash": token}


def review_document_request(request_id: int, reviewer_id: int, status: str, note: str = "") -> None:
    """Approve or reject a pending request as an Admin/Faculty user."""
    if status not in {"Approved", "Rejected"}:
        raise ValueError("Review status must be Approved or Rejected.")
    with get_connection() as con:
        reviewer = con.execute("SELECT role FROM users WHERE id = ?", (reviewer_id,)).fetchone()
        if not reviewer or reviewer["role"] != "Admin/Faculty":
            raise PermissionError("Only Admin/Faculty users can review requests.")
        result = con.execute(
            "UPDATE document_requests SET status = ?, reviewed_by = ?, reviewed_at = CURRENT_TIMESTAMP, review_note = ? WHERE id = ? AND status = 'Pending'",
            (status, reviewer_id, note.strip(), request_id),
        )
        if result.rowcount != 1:
            raise ValueError("Request not found or it has already been reviewed.")


def create_booking(user_id: int, resource_name: str, resource_type: str, booking_date: str, time_slot: str, purpose: str) -> int:
    """Reserve a resource; database uniqueness prevents double-booking a slot."""
    if resource_type not in {"Classroom", "Lab", "Auditorium"}:
        raise ValueError("Unsupported resource type.")
    try:
        parsed_date = date.fromisoformat(booking_date)
    except ValueError as exc:
        raise ValueError("Date must use YYYY-MM-DD format.") from exc
    if parsed_date < date.today():
        raise ValueError("Bookings must be for today or a future date.")
    if not resource_name.strip() or not time_slot.strip() or not purpose.strip():
        raise ValueError("Resource, time slot, and purpose are required.")
    with get_connection() as con:
        try:
            cursor = con.execute(
                "INSERT INTO resource_bookings (user_id, resource_name, resource_type, booking_date, time_slot, purpose) VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, resource_name.strip(), resource_type, booking_date, time_slot.strip(), purpose.strip()),
            )
        except sqlite3.IntegrityError as exc:
            if "UNIQUE constraint failed" in str(exc):
                raise ValueError("That resource is already booked for this date and time slot.") from exc
            raise
        return cursor.lastrowid


if __name__ == "__main__":
    init_db()
    print(f"CAMPUSOS database ready: {DB_PATH}")