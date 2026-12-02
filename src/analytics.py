import pandas as pd
from src.database import get_connection


def _query(sql, params=()):
    with get_connection() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def dashboard_metrics():
    row = _query("""
        SELECT COUNT(*) AS total,
               SUM(CASE WHEN lower(trim(coalesce(call_type,'')))='new call' THEN 1 ELSE 0 END) AS new_calls,
               SUM(CASE WHEN lower(trim(coalesce(call_type,''))) IN ('follow up','follow-up','followup') THEN 1 ELSE 0 END) AS followups,
               SUM(CASE WHEN lower(trim(coalesce(contact_status,'')))='spoken' THEN 1 ELSE 0 END) AS spoken,
               SUM(CASE WHEN lower(trim(coalesce(contact_status,''))) IN ('not spoken','notspoke','not contacted') THEN 1 ELSE 0 END) AS not_spoken,
               SUM(CASE WHEN situation_group='Needs Review' OR classification_status='Needs Review' THEN 1 ELSE 0 END) AS review
        FROM call_logs
    """).iloc[0].fillna(0)
    onboarding = int(_query("SELECT COUNT(*) AS n FROM onboarding").iloc[0]["n"])
    return {
        "Total calling records": int(row["total"]),
        "New calls": int(row["new_calls"]),
        "Follow-up calls": int(row["followups"]),
        "Spoken records": int(row["spoken"]),
        "Needs review": int(row["review"]),
        "Onboarding records": onboarding,
    }


def call_situation_summary():
    return _query("""
        SELECT COALESCE(NULLIF(situation_group,''),'Needs Review') AS Situation,
               COUNT(*) AS Records,
               ROUND(100.0 * COUNT(*) / NULLIF((SELECT COUNT(*) FROM call_logs),0), 1) AS Percentage,
               SUM(CASE WHEN lower(coalesce(call_type,'')) IN ('follow up','follow-up','followup') THEN 1 ELSE 0 END) AS Follow_ups,
               SUM(CASE WHEN lower(coalesce(contact_status,''))='spoken' THEN 1 ELSE 0 END) AS Spoken
        FROM call_logs GROUP BY Situation ORDER BY Records DESC
    """)


def employee_situation_summary():
    return _query("""
        SELECT COALESCE(NULLIF(assigned_employee,''),'Unassigned') AS Employee,
               COALESCE(NULLIF(situation_group,''),'Needs Review') AS Situation,
               COUNT(*) AS Records
        FROM call_logs GROUP BY Employee, Situation ORDER BY Employee, Records DESC
    """)


def employee_summary():
    return _query("""
        SELECT COALESCE(NULLIF(assigned_employee,''),'Unassigned') AS Employee,
               COUNT(*) AS Call_Records,
               SUM(CASE WHEN lower(coalesce(contact_status,''))='spoken' THEN 1 ELSE 0 END) AS Spoken,
               SUM(CASE WHEN lower(coalesce(call_type,''))='new call' THEN 1 ELSE 0 END) AS New_Calls,
               SUM(CASE WHEN lower(coalesce(call_type,'')) IN ('follow up','follow-up','followup') THEN 1 ELSE 0 END) AS Follow_ups,
               SUM(CASE WHEN situation_group='Needs Review' THEN 1 ELSE 0 END) AS Needs_Review
        FROM call_logs GROUP BY Employee ORDER BY Call_Records DESC
    """)


def contact_status_summary():
    return _query("""
        SELECT COALESCE(NULLIF(contact_status,''),'Not specified') AS Status,
               COUNT(*) AS Records
        FROM call_logs GROUP BY Status ORDER BY Records DESC
    """)


def followup_summary():
    return _query("""
        SELECT COUNT(*) AS Followup_Records,
               SUM(CASE WHEN date(follow_up_date) < date('now','localtime')
                         AND lower(coalesce(follow_up_flag,'')) IN ('yes','y','true','1')
                        THEN 1 ELSE 0 END) AS Overdue,
               SUM(CASE WHEN date(follow_up_date) = date('now','localtime')
                         AND lower(coalesce(follow_up_flag,'')) IN ('yes','y','true','1')
                        THEN 1 ELSE 0 END) AS Due_Today,
               SUM(CASE WHEN date(follow_up_date) > date('now','localtime')
                         AND lower(coalesce(follow_up_flag,'')) IN ('yes','y','true','1')
                        THEN 1 ELSE 0 END) AS Upcoming
        FROM call_logs
        WHERE lower(coalesce(call_type,'')) IN ('follow up','follow-up','followup')
           OR lower(coalesce(follow_up_flag,'')) IN ('yes','y','true','1')
    """).iloc[0].fillna(0).to_dict()


def overdue_followups():
    return _query("""
        SELECT activity_date AS Call_Date, follow_up_date AS Followup_Date,
               assigned_employee AS Employee, call_type AS Call_Type,
               contact_status AS Contact_Status, situation_group AS Situation,
               remarks AS Original_Remark
        FROM call_logs
        WHERE date(follow_up_date) < date('now','localtime')
          AND lower(coalesce(follow_up_flag,'')) IN ('yes','y','true','1')
        ORDER BY date(follow_up_date)
    """)


def daily_call_trend():
    return _query("""
        SELECT date(activity_date) AS Call_Date, COUNT(*) AS Records,
               SUM(CASE WHEN lower(coalesce(call_type,''))='new call' THEN 1 ELSE 0 END) AS New_Calls,
               SUM(CASE WHEN lower(coalesce(call_type,'')) IN ('follow up','follow-up','followup') THEN 1 ELSE 0 END) AS Follow_ups
        FROM call_logs
        WHERE date(activity_date) IS NOT NULL
        GROUP BY date(activity_date) ORDER BY date(activity_date)
    """)


def call_type_trend():
    return _query("""
        SELECT date(activity_date) AS Call_Date,
               SUM(CASE WHEN lower(coalesce(call_type,''))='new call' THEN 1 ELSE 0 END) AS New_Calls,
               SUM(CASE WHEN lower(coalesce(call_type,'')) IN ('follow up','follow-up','followup') THEN 1 ELSE 0 END) AS Follow_ups
        FROM call_logs WHERE date(activity_date) IS NOT NULL
        GROUP BY date(activity_date) ORDER BY date(activity_date)
    """)


def unclassified_remarks():
    return _query("""
        SELECT call_id AS Record_ID, activity_date AS Call_Date,
               assigned_employee AS Employee, remarks AS Original_Remark,
               situation_group AS Situation, classification_status AS Status
        FROM call_logs
        WHERE situation_group='Needs Review' OR classification_status='Needs Review'
        ORDER BY date(activity_date) DESC, call_id DESC
    """)


def repeat_situation_summary():
    return _query("""
        SELECT assigned_employee AS Employee, situation_group AS Situation,
               COUNT(*) AS Records,
               COUNT(DISTINCT date(activity_date)) AS Active_Days
        FROM call_logs
        WHERE situation_group IS NOT NULL AND situation_group <> ''
        GROUP BY assigned_employee, situation_group
        ORDER BY Records DESC
    """)


def update_classification(actor_id, call_id, new_situation):
    """Admin-only manual correction; keep original remark and audit correction flag."""
    allowed = {
        "Already Started", "Not Interested", "Funds Not Available",
        "Language Barrier", "Interested – Start Later", "Unable to Connect",
        "Special / Internal Case", "Needs Review",
    }
    if new_situation not in allowed:
        raise ValueError("Select a valid situation category.")
    with get_connection() as conn:
        actor = conn.execute(
            "SELECT role, is_active FROM users WHERE user_id=?", (actor_id,)
        ).fetchone()
        if actor is None or actor["role"] != "admin" or not actor["is_active"]:
            raise PermissionError("Only an active administrator can correct classifications.")
        result = conn.execute("""
            UPDATE call_logs
            SET situation_group=?, corrected_situation=?,
                classification_corrected=1, classification_status='Manually Corrected'
            WHERE call_id=?
        """, (new_situation, new_situation, call_id))
        if result.rowcount == 0:
            raise ValueError("Call record not found.")


def funnel_summary():
    return _query("""
        SELECT onboarding_situation AS Situation, funnel_stage AS Stage,
               COUNT(*) AS Records
        FROM onboarding GROUP BY onboarding_situation, funnel_stage
        ORDER BY Records DESC
    """)


def onboarding_blocker_summary():
    columns = {
        "OCR Pending": "ocr_pending",
        "KYC Compliance Pending": "kyc_compliance_pending",
        "KRA Verification Pending": "kra_verification_pending",
        "Bank Verification Pending": "bank_verification_pending",
        "Bank Verification Pending": "bank_verification_pending",
        "FATCA Verification Pending": "fatca_verification_pending",
        "Gmail Verification Pending": "gmail_verification_pending",
        "Truecaller Verification Pending": "truecaller_verification_pending",
        "Aadhaar-PAN Link Pending": "aadhaar_pan_link_pending",
    }
    parts = [
        f"SELECT '{label}' AS Blocker, COALESCE(SUM({column}),0) AS Records FROM onboarding"
        for label, column in columns.items()
    ]
    return _query(" UNION ALL ".join(parts) + " ORDER BY Records DESC")


def onboarding_stage_summary():
    return _query("""
        SELECT funnel_stage AS Stage, COUNT(*) AS Records,
               SUM(CASE WHEN lower(platform)='app' THEN 1 ELSE 0 END) AS App,
               SUM(CASE WHEN lower(platform)='web' THEN 1 ELSE 0 END) AS Web
        FROM onboarding GROUP BY funnel_stage ORDER BY Records DESC
    """)


# ---------------------------------------------------------------------------
# Employee self-service calling workspace
# ---------------------------------------------------------------------------

def employee_call_summary(user_id, employee_code):
    """Return personal call metrics only; imported rows match the employee code."""
    row = _query("""
        SELECT COUNT(*) AS total,
               SUM(CASE WHEN lower(trim(coalesce(call_type,'')))='new call' THEN 1 ELSE 0 END) AS new_calls,
               SUM(CASE WHEN lower(replace(trim(coalesce(call_type,'')),'-',' ')) IN ('follow up','followup') THEN 1 ELSE 0 END) AS followups,
               SUM(CASE WHEN lower(trim(coalesce(contact_status,'')))='spoken' THEN 1 ELSE 0 END) AS spoken,
               SUM(CASE WHEN situation_group='Needs Review' OR classification_status='Needs Review' THEN 1 ELSE 0 END) AS review
        FROM call_logs
        WHERE created_by_user_id = ?
           OR (? <> '' AND lower(trim(coalesce(assigned_employee,''))) = lower(trim(?)))
    """, (user_id, employee_code or "", employee_code or "")).iloc[0].fillna(0)
    return {k: int(v) for k, v in {
        "Total calls": row["total"], "New calls": row["new_calls"],
        "Follow-ups": row["followups"], "Spoken": row["spoken"],
        "Needs review": row["review"]
    }.items()}


def employee_call_history(user_id, employee_code, limit=500):
    return _query("""
        SELECT call_id AS Record_ID, activity_date AS Call_Date,
               call_type AS Call_Type, customer_ref AS Customer_Reference,
               issue_category AS Issue_Category,
               COALESCE(NULLIF(corrected_situation,''), situation_group) AS Situation,
               contact_status AS Contact_Status,
               call_duration_min AS Duration_Minutes,
               follow_up_flag AS Follow_Up_Required,
               follow_up_date AS Follow_Up_Date,
               onboarding_stage AS Onboarding_Stage,
               remarks AS Remark
        FROM call_logs
        WHERE created_by_user_id = ?
           OR (? <> '' AND lower(trim(coalesce(assigned_employee,''))) = lower(trim(?)))
        ORDER BY date(activity_date) DESC, call_id DESC
        LIMIT ?
    """, (user_id, employee_code or "", employee_code or "", int(limit)))


def employee_situation_breakdown(user_id, employee_code):
    return _query("""
        SELECT COALESCE(NULLIF(corrected_situation,''), NULLIF(situation_group,''), 'Needs Review') AS Situation,
               COUNT(*) AS Records
        FROM call_logs
        WHERE created_by_user_id = ?
           OR (? <> '' AND lower(trim(coalesce(assigned_employee,''))) = lower(trim(?)))
        GROUP BY Situation ORDER BY Records DESC
    """, (user_id, employee_code or "", employee_code or ""))


def employee_daily_trend(user_id, employee_code):
    return _query("""
        SELECT date(activity_date) AS Call_Date, COUNT(*) AS Records
        FROM call_logs
        WHERE (created_by_user_id = ?
           OR (? <> '' AND lower(trim(coalesce(assigned_employee,''))) = lower(trim(?))))
          AND date(activity_date) IS NOT NULL
        GROUP BY date(activity_date) ORDER BY date(activity_date)
    """, (user_id, employee_code or "", employee_code or ""))


def employee_followups(user_id, employee_code):
    return _query("""
        SELECT call_id AS Record_ID, activity_date AS Call_Date,
               follow_up_date AS Follow_Up_Date, call_type AS Call_Type,
               COALESCE(NULLIF(corrected_situation,''), situation_group) AS Situation,
               contact_status AS Contact_Status, remarks AS Remark
        FROM call_logs
        WHERE (created_by_user_id = ?
           OR (? <> '' AND lower(trim(coalesce(assigned_employee,''))) = lower(trim(?))))
          AND lower(coalesce(follow_up_flag,'')) IN ('yes','y','true','1')
        ORDER BY date(follow_up_date), call_id DESC
    """, (user_id, employee_code or "", employee_code or ""))


def add_employee_call(user_id, call_data):
    """Insert one call owned by the authenticated employee."""
    from datetime import date
    required = ["call_type", "issue_category", "contact_status", "remarks"]
    for field in required:
        if not str(call_data.get(field, "")).strip():
            raise ValueError(f"{field.replace('_', ' ').title()} is required.")
    if call_data["call_type"] not in {"New Call", "Follow-up Call"}:
        raise ValueError("Choose a valid call type.")
    try:
        duration = float(call_data.get("call_duration_min") or 0)
    except (TypeError, ValueError):
        raise ValueError("Call duration must be a number.")
    if duration < 0:
        raise ValueError("Call duration cannot be negative.")

    from src.call_classifier import classify_remark
    classification = classify_remark(call_data["remarks"])
    with get_connection() as conn:
        user = conn.execute(
            "SELECT user_id, role, employee_code, is_active FROM users WHERE user_id=?",
            (user_id,)
        ).fetchone()
        if user is None or user["role"] != "employee" or not user["is_active"]:
            raise PermissionError("An active employee account is required to add a call.")
        cursor = conn.execute("""
            INSERT INTO call_logs (
                activity_date, call_type, follow_up_date, assigned_employee,
                contact_status, follow_up_flag, remarks, situation_group,
                classification_status, created_by_user_id, customer_ref,
                issue_category, call_duration_min, onboarding_stage
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            call_data.get("activity_date") or date.today().isoformat(),
            call_data["call_type"], call_data.get("follow_up_date") or None,
            user["employee_code"], call_data["contact_status"],
            "Yes" if call_data.get("follow_up_required") else "No",
            call_data["remarks"].strip(), classification["situation"],
            classification["classification_status"], user_id,
            (call_data.get("customer_ref") or "").strip() or None,
            call_data["issue_category"], duration,
            (call_data.get("onboarding_stage") or "").strip() or None,
        ))
        return int(cursor.lastrowid)
