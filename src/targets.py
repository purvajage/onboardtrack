"""Admin-assigned employee call targets and in-app notifications."""
from datetime import date
from src.database import get_connection


def ensure_target_tables():
    with get_connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS call_targets (
            target_id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_user_id INTEGER NOT NULL,
            target_calls INTEGER NOT NULL CHECK(target_calls > 0),
            start_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            assigned_by INTEGER NOT NULL,
            assigned_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            is_active INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY(employee_user_id) REFERENCES users(user_id),
            FOREIGN KEY(assigned_by) REFERENCES users(user_id)
        );
        CREATE TABLE IF NOT EXISTS user_notifications (
            notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            is_read INTEGER NOT NULL DEFAULT 0,
            target_id INTEGER,
            FOREIGN KEY(user_id) REFERENCES users(user_id),
            FOREIGN KEY(target_id) REFERENCES call_targets(target_id)
        );
        CREATE INDEX IF NOT EXISTS idx_targets_employee ON call_targets(employee_user_id, is_active);
        CREATE INDEX IF NOT EXISTS idx_notifications_user ON user_notifications(user_id, is_read);
        """)


def _require_admin(conn, actor_id):
    row = conn.execute("SELECT role,is_active FROM users WHERE user_id=?", (actor_id,)).fetchone()
    if not row or row['role'] != 'admin' or not row['is_active']:
        raise PermissionError('Only an active administrator can assign targets.')


def employee_call_count(employee_user_id, start_date=None, end_date=None):
    with get_connection() as conn:
        emp = conn.execute("SELECT employee_code FROM users WHERE user_id=? AND role='employee'", (employee_user_id,)).fetchone()
        if not emp:
            raise ValueError('Employee account not found.')
        code = emp['employee_code'] or ''
        sql = "SELECT COUNT(*) AS n FROM call_logs WHERE (created_by_user_id=? OR (?<>'' AND lower(trim(coalesce(assigned_employee,'')))=lower(trim(?))))"
        params = [employee_user_id, code, code]
        if start_date:
            sql += " AND date(activity_date)>=date(?)"; params.append(str(start_date))
        if end_date:
            sql += " AND date(activity_date)<=date(?)"; params.append(str(end_date))
        return int(conn.execute(sql, params).fetchone()['n'])


def assign_target(actor_id, employee_user_id, target_calls, start_date, due_date):
    target_calls = int(target_calls)
    start_date, due_date = str(start_date), str(due_date)
    if target_calls <= 0:
        raise ValueError('Target calls must be greater than zero.')
    try:
        start, due = date.fromisoformat(start_date), date.fromisoformat(due_date)
    except ValueError as exc:
        raise ValueError('Enter valid target dates.') from exc
    if due < start:
        raise ValueError('Deadline cannot be earlier than the start date.')
    with get_connection() as conn:
        _require_admin(conn, actor_id)
        employee = conn.execute("SELECT user_id,employee_name,username,is_active FROM users WHERE user_id=? AND role='employee'", (employee_user_id,)).fetchone()
        if not employee or not employee['is_active']:
            raise ValueError('Select an active employee account.')
        conn.execute("UPDATE call_targets SET is_active=0 WHERE employee_user_id=? AND is_active=1", (employee_user_id,))
        cur = conn.execute("INSERT INTO call_targets(employee_user_id,target_calls,start_date,due_date,assigned_by) VALUES(?,?,?,?,?)", (employee_user_id,target_calls,start_date,due_date,actor_id))
        target_id = int(cur.lastrowid)
        who = employee['employee_name'] or employee['username']
        conn.execute("INSERT INTO user_notifications(user_id,title,message,target_id) VALUES(?,?,?,?)", (employee_user_id,'New call target assigned',f'Your target is {target_calls} calls from {start_date} to {due_date}.',target_id))
        return target_id


def list_targets(actor_id=None, employee_user_id=None):
    with get_connection() as conn:
        if employee_user_id is not None:
            rows = conn.execute("SELECT t.*,u.employee_name,u.employee_code,u.username FROM call_targets t JOIN users u ON u.user_id=t.employee_user_id WHERE t.employee_user_id=? ORDER BY t.assigned_at DESC", (employee_user_id,)).fetchall()
        else:
            _require_admin(conn, actor_id)
            rows = conn.execute("SELECT t.*,u.employee_name,u.employee_code,u.username FROM call_targets t JOIN users u ON u.user_id=t.employee_user_id ORDER BY t.assigned_at DESC").fetchall()
    result=[]
    for r in rows:
        d=dict(r); d['completed_calls']=employee_call_count(d['employee_user_id'],d['start_date'],d['due_date']); d['remaining_calls']=max(0,d['target_calls']-d['completed_calls']); d['progress_pct']=min(100,round(100*d['completed_calls']/d['target_calls'],1))
        result.append(d)
    return result


def get_notifications(user_id, unread_only=False):
    with get_connection() as conn:
        sql="SELECT notification_id,title,message,created_at,is_read,target_id FROM user_notifications WHERE user_id=?"
        if unread_only: sql += " AND is_read=0"
        sql += " ORDER BY created_at DESC,notification_id DESC LIMIT 50"
        return [dict(r) for r in conn.execute(sql,(user_id,)).fetchall()]


def mark_notifications_read(user_id):
    with get_connection() as conn:
        conn.execute("UPDATE user_notifications SET is_read=1 WHERE user_id=?",(user_id,))
