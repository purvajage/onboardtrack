from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "onboardtrack.db"

# Verified against the supplied 16-column TSV export. Column 14 (zero-based)
# is the free-text call remark; column 15 is empty in the supplied sample.
CALL_COLUMNS = [
    "activity_date", "customer_ref", "customer_name", "call_type",
    "follow_up_date", "assigned_employee", "team", "call_time",
    "contact_status", "original_customer_date", "follow_up_flag",
    "campaign", "call_created_at", "call_updated_at", "remarks", "unused_extra"
]

ONBOARDING_FIELDS = [
    "client_detail_id_incr", "client_id", "created_timestamp",
    "updated_timestamp", "funnel_stage", "stage_order", "platform",
    "ocr_push_status", "is_kyc_compliant", "is_kra_verified",
    "is_bank_verified", "is_fatca_verified", "is_aadhar_linked_pan",
    "is_gmail_verified", "is_truecaller_verified"
]
