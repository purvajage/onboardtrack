"""Customer directory and interaction timeline with role-scoped access."""
from src.database import get_connection

def ensure_customer_table():
    with get_connection() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_ref TEXT PRIMARY KEY,
            customer_label TEXT,
            customer_status TEXT NOT NULL DEFAULT 'Active',
            assigned_employee_code TEXT,
            notes TEXT,
            created_by_user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(created_by_user_id) REFERENCES users(user_id)
        )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_customers_employee ON customers(assigned_employee_code)")

def _actor(conn, actor_id):
    actor = conn.execute(
        "SELECT user_id, role, employee_code, is_active FROM users WHERE user_id=?",
        (actor_id,)
    ).fetchone()
    if actor is None or not actor["is_active"]:
        raise PermissionError("An active account is required.")
    return actor

def create_customer(actor_id, customer_ref, customer_label="", status="Active",
                    assigned_employee_code=None, notes=""):
    ref = (customer_ref or "").strip()
    if not ref:
        raise ValueError("Customer reference is required.")
    if status not in {"Active", "Follow-up", "Onboarded", "Inactive"}:
        raise ValueError("Invalid customer status.")
    with get_connection() as conn:
        actor = _actor(conn, actor_id)
        if actor["role"] == "employee":
            assigned_employee_code = actor["employee_code"]
        elif actor["role"] != "admin":
            raise PermissionError("Not authorised.")
        try:
            conn.execute("""
                INSERT INTO customers
                (customer_ref, customer_label, customer_status, assigned_employee_code,
                 notes, created_by_user_id)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (ref, (customer_label or "").strip() or None, status,
                  (assigned_employee_code or "").strip() or None,
                  (notes or "").strip() or None, actor_id))
        except Exception as exc:
            if "UNIQUE" in str(exc).upper():
                raise ValueError("This customer reference already exists.") from exc
            raise

def list_customers(actor_id, search_text=""):
    with get_connection() as conn:
        actor = _actor(conn, actor_id)
        sql = """
            SELECT c.customer_ref, c.customer_label, c.customer_status,
                   c.assigned_employee_code, c.notes, c.created_at, c.updated_at,
                   COALESCE(u.employee_name, u.username, c.assigned_employee_code) AS assigned_employee
            FROM customers c
            LEFT JOIN users u ON u.employee_code = c.assigned_employee_code
        """
        params = []
        if actor["role"] == "employee":
            sql += " WHERE c.assigned_employee_code = ?"
            params.append(actor["employee_code"])
        elif actor["role"] != "admin":
            raise PermissionError("Not authorised.")
        if search_text.strip():
            clause = "customer_ref LIKE ? OR customer_label LIKE ?"
            sql += (" AND " if " WHERE " in sql else " WHERE ") + f"({clause})"
            params.extend([f"%{search_text.strip()}%", f"%{search_text.strip()}%"])
        sql += " ORDER BY c.updated_at DESC"
        return [dict(row) for row in conn.execute(sql, params).fetchall()]

def update_customer(actor_id, customer_ref, status=None, assigned_employee_code=None, notes=None):
    with get_connection() as conn:
        actor = _actor(conn, actor_id)
        row = conn.execute("SELECT * FROM customers WHERE customer_ref=?", (customer_ref,)).fetchone()
        if row is None:
            raise ValueError("Customer not found.")
        if actor["role"] == "employee":
            if row["assigned_employee_code"] != actor["employee_code"]:
                raise PermissionError("You can update only your assigned customers.")
            assigned_employee_code = actor["employee_code"]
        elif actor["role"] != "admin":
            raise PermissionError("Not authorised.")
        new_status = status or row["customer_status"]
        if new_status not in {"Active", "Follow-up", "Onboarded", "Inactive"}:
            raise ValueError("Invalid customer status.")
        new_owner = assigned_employee_code if actor["role"] == "admin" else row["assigned_employee_code"]
        new_notes = row["notes"] if notes is None else (notes.strip() or None)
        conn.execute("""
            UPDATE customers SET customer_status=?, assigned_employee_code=?,
            notes=?, updated_at=CURRENT_TIMESTAMP WHERE customer_ref=?
        """, (new_status, new_owner, new_notes, customer_ref))

def customer_interactions(actor_id, customer_ref):
    with get_connection() as conn:
        actor = _actor(conn, actor_id)
        customer = conn.execute("SELECT * FROM customers WHERE customer_ref=?", (customer_ref,)).fetchone()
        if customer is None:
            return []
        if actor["role"] == "employee" and customer["assigned_employee_code"] != actor["employee_code"]:
            raise PermissionError("You can view only your assigned customers.")
        rows = conn.execute("""
            SELECT activity_date, call_type, assigned_employee, contact_status,
                   situation_group, issue_category, call_duration_min,
                   follow_up_date, follow_up_flag, remarks
            FROM call_logs WHERE customer_ref=?
            ORDER BY activity_date DESC, call_id DESC
        """, (customer_ref,)).fetchall()
        return [dict(row) for row in rows]
