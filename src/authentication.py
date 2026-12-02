"""Database-backed authentication and role-based account management.

Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes.
Only an initial administrator can be created without an actor account.
All later account-management actions require an active administrator.
"""
import hashlib
import hmac
import secrets
import sqlite3

from src.database import get_connection

ITERATIONS = 310_000
MIN_PASSWORD_LENGTH = 10


def _hash_password(password: str) -> tuple[str, str]:
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(
            f"Password must contain at least {MIN_PASSWORD_LENGTH} characters."
        )
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, ITERATIONS
    )
    return digest.hex(), salt.hex()


def _verify_password(password: str, password_hash: str, salt_hex: str) -> bool:
    if not isinstance(password, str):
        return False
    try:
        salt = bytes.fromhex(salt_hex)
    except (TypeError, ValueError):
        return False
    candidate = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, ITERATIONS
    ).hex()
    return hmac.compare_digest(candidate, password_hash)


def _require_active_admin(conn, actor_id: int) -> None:
    actor = conn.execute(
        "SELECT role, is_active FROM users WHERE user_id = ?", (actor_id,)
    ).fetchone()
    if actor is None or actor["role"] != "admin" or not actor["is_active"]:
        raise PermissionError("Only an active administrator can perform this action.")


def count_admins() -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS total FROM users WHERE role = 'admin'"
        ).fetchone()
    return int(row["total"])


def create_user(
    username: str,
    password: str,
    role: str,
    employee_code: str | None = None,
    employee_name: str | None = None,
    created_by: int | None = None,
) -> int:
    """Create the first admin, or create an account when called by an active admin."""
    username = (username or "").strip()
    role = (role or "").strip().lower()

    if not username:
        raise ValueError("Username is required.")
    if role not in {"admin", "employee"}:
        raise ValueError("Role must be admin or employee.")

    if role == "employee":
        employee_code = (employee_code or "").strip()
        employee_name = (employee_name or "").strip()
        if not employee_code or not employee_name:
            raise ValueError("Employee ID and employee name are required.")
    else:
        employee_code = None
        employee_name = None

    password_hash, password_salt = _hash_password(password)

    try:
        with get_connection() as conn:
            existing_admins = conn.execute(
                "SELECT COUNT(*) AS total FROM users WHERE role = 'admin'"
            ).fetchone()["total"]

            if existing_admins == 0:
                if role != "admin" or created_by is not None:
                    raise PermissionError(
                        "Create the first administrator using setup_admin.py."
                    )
            else:
                if created_by is None:
                    raise PermissionError(
                        "An active administrator must create this account."
                    )
                _require_active_admin(conn, created_by)

            cursor = conn.execute(
                """
                INSERT INTO users (
                    username, password_hash, password_salt, role,
                    employee_code, employee_name, created_by
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    username, password_hash, password_salt, role,
                    employee_code or None, employee_name or None, created_by
                ),
            )
            return int(cursor.lastrowid)
    except sqlite3.IntegrityError as exc:
        message = str(exc).lower()
        if "username" in message:
            raise ValueError("That username already exists.") from exc
        if "employee_code" in message:
            raise ValueError("That employee ID is already assigned.") from exc
        raise ValueError("Could not create the account. Check the details.") from exc


def authenticate_user(username: str, password: str) -> dict | None:
    username = (username or "").strip()
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT user_id, username, password_hash, password_salt,
                   role, employee_code, employee_name, is_active
            FROM users
            WHERE username = ? COLLATE NOCASE
            """,
            (username,),
        ).fetchone()

    if row is None or not row["is_active"]:
        return None
    if not _verify_password(password, row["password_hash"], row["password_salt"]):
        return None

    return {
        "user_id": row["user_id"],
        "username": row["username"],
        "role": row["role"],
        "employee_code": row["employee_code"],
        "employee_name": row["employee_name"],
    }


def get_active_user(user_id: int) -> dict | None:
    """Reload account state on each app rerun, so disabled users lose access."""
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT user_id, username, role, employee_code, employee_name
            FROM users WHERE user_id = ? AND is_active = 1
            """,
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def list_users(actor_id: int) -> list[dict]:
    with get_connection() as conn:
        _require_active_admin(conn, actor_id)
        rows = conn.execute(
            """
            SELECT user_id, username, role, employee_code, employee_name,
                   is_active, created_at
            FROM users ORDER BY role, username
            """
        ).fetchall()
    return [dict(row) for row in rows]


def set_user_active(actor_id: int, target_user_id: int, is_active: bool) -> None:
    with get_connection() as conn:
        _require_active_admin(conn, actor_id)
        target = conn.execute(
            "SELECT role, is_active FROM users WHERE user_id = ?",
            (target_user_id,),
        ).fetchone()
        if target is None:
            raise ValueError("User account not found.")

        if target["role"] == "admin" and not is_active and target["is_active"]:
            active_admins = conn.execute(
                "SELECT COUNT(*) AS total FROM users "
                "WHERE role = 'admin' AND is_active = 1"
            ).fetchone()["total"]
            if active_admins <= 1:
                raise ValueError("You cannot disable the last active administrator.")

        conn.execute(
            "UPDATE users SET is_active = ? WHERE user_id = ?",
            (1 if is_active else 0, target_user_id),
        )


def reset_user_password(
    actor_id: int, target_user_id: int, new_password: str
) -> None:
    """Allow an admin to reset another account's password."""
    password_hash, password_salt = _hash_password(new_password)
    with get_connection() as conn:
        _require_active_admin(conn, actor_id)
        result = conn.execute(
            """
            UPDATE users
            SET password_hash = ?, password_salt = ?
            WHERE user_id = ?
            """,
            (password_hash, password_salt, target_user_id),
        )
        if result.rowcount == 0:
            raise ValueError("User account not found.")


def change_own_password(
    user_id: int, current_password: str, new_password: str
) -> None:
    """Let a signed-in user change their own password."""
    new_hash, new_salt = _hash_password(new_password)
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT password_hash, password_salt, is_active
            FROM users WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()
        if row is None or not row["is_active"]:
            raise PermissionError("This account is not active.")
        if not _verify_password(
            current_password, row["password_hash"], row["password_salt"]
        ):
            raise ValueError("Current password is incorrect.")
        conn.execute(
            "UPDATE users SET password_hash = ?, password_salt = ? WHERE user_id = ?",
            (new_hash, new_salt, user_id),
        )
