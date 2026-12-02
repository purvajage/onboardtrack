import sqlite3
from src.config import DB_PATH, DATA_DIR


def get_connection():
    """Open a SQLite connection and return rows as dictionary-like objects."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create application tables if they do not already exist."""
    with get_connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS call_logs (
            call_id INTEGER PRIMARY KEY AUTOINCREMENT,
            activity_date TEXT, call_type TEXT, follow_up_date TEXT,
            assigned_employee TEXT, team TEXT, call_time TEXT,
            contact_status TEXT, original_customer_date TEXT,
            follow_up_flag TEXT, campaign TEXT, call_created_at TEXT,
            call_updated_at TEXT, remarks TEXT, situation_group TEXT,
            classification_status TEXT DEFAULT 'Needs Review',
            corrected_situation TEXT, classification_corrected INTEGER NOT NULL DEFAULT 0,
            created_by_user_id INTEGER, customer_ref TEXT, issue_category TEXT,
            call_duration_min REAL, onboarding_stage TEXT,
            FOREIGN KEY(created_by_user_id) REFERENCES users(user_id)
        );

        CREATE TABLE IF NOT EXISTS onboarding (
            record_id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_timestamp TEXT, updated_timestamp TEXT,
            funnel_stage TEXT, stage_order INTEGER, platform TEXT,
            ocr_push_status TEXT, is_kyc_compliant INTEGER,
            is_kra_verified INTEGER, is_bank_verified INTEGER,
            is_fatca_verified INTEGER, is_aadhar_linked_pan INTEGER,
            is_gmail_verified INTEGER, is_truecaller_verified INTEGER,
            onboarding_situation TEXT,
            ocr_pending INTEGER, kyc_compliance_pending INTEGER,
            kra_verification_pending INTEGER, bank_verification_pending INTEGER,
            fatca_verification_pending INTEGER, gmail_verification_pending INTEGER,
            truecaller_verification_pending INTEGER, aadhaar_pan_link_pending INTEGER
        );

        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            password_salt TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'employee')),
            employee_code TEXT UNIQUE,
            employee_name TEXT,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_by INTEGER,
            FOREIGN KEY(created_by) REFERENCES users(user_id)
        );

        CREATE INDEX IF NOT EXISTS idx_call_date ON call_logs(activity_date);
        CREATE INDEX IF NOT EXISTS idx_call_employee ON call_logs(assigned_employee);
        CREATE INDEX IF NOT EXISTS idx_call_situation ON call_logs(situation_group);
        CREATE INDEX IF NOT EXISTS idx_onboarding_stage ON onboarding(funnel_stage);
        CREATE INDEX IF NOT EXISTS idx_onboarding_situation ON onboarding(onboarding_situation);
        CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);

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
        """)
        # Additive migrations keep databases created by earlier project versions usable.
        existing = {row["name"] for row in conn.execute("PRAGMA table_info(call_logs)").fetchall()}
        migrations = {
            "classification_status": "TEXT DEFAULT 'Needs Review'",
            "corrected_situation": "TEXT",
            "classification_corrected": "INTEGER NOT NULL DEFAULT 0",
            "created_by_user_id": "INTEGER",
            "customer_ref": "TEXT",
            "issue_category": "TEXT",
            "call_duration_min": "REAL",
            "onboarding_stage": "TEXT",
        }
        for column, definition in migrations.items():
            if column not in existing:
                conn.execute(f"ALTER TABLE call_logs ADD COLUMN {column} {definition}")
