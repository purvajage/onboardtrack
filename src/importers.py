"""Database import services for calling and onboarding uploads."""
from src.database import get_connection
from src.processors import process_calls, process_onboarding


def import_call_file(file_object):
    """Import TXT/TSV or JSON/JSONL calling records without customer identifiers."""
    filename = getattr(file_object, "name", None)
    df = process_calls(file_object, filename=filename)
    columns = [
        "activity_date", "call_type", "follow_up_date", "assigned_employee",
        "team", "call_time", "contact_status", "original_customer_date",
        "follow_up_flag", "campaign", "call_created_at", "call_updated_at",
        "remarks", "situation_group", "classification_status"
    ]
    missing = [column for column in columns if column not in df.columns]
    if missing:
        raise ValueError("Processed calling data is missing required fields: " + ", ".join(missing))
    # Never write Client Code or Client Name to the database.
    safe_frame = df[columns].copy()
    with get_connection() as conn:
        safe_frame.to_sql("call_logs", conn, if_exists="append", index=False)
    return len(safe_frame)


def import_onboarding_file(file_object):
    """Import onboarding CSV records into the onboarding table."""
    df = process_onboarding(file_object)
    rename = {
        "OCR Pending": "ocr_pending",
        "KYC Compliance Pending": "kyc_compliance_pending",
        "KRA Verification Pending": "kra_verification_pending",
        "Bank Verification Pending": "bank_verification_pending",
        "FATCA Verification Pending": "fatca_verification_pending",
        "Gmail Verification Pending": "gmail_verification_pending",
        "Truecaller Verification Pending": "truecaller_verification_pending",
        "Aadhaar-PAN Link Pending": "aadhaar_pan_link_pending",
    }
    df = df.rename(columns=rename)
    columns = [
        "created_timestamp", "updated_timestamp", "funnel_stage", "stage_order",
        "platform", "ocr_push_status", "is_kyc_compliant", "is_kra_verified",
        "is_bank_verified", "is_fatca_verified", "is_aadhar_linked_pan",
        "is_gmail_verified", "is_truecaller_verified", "onboarding_situation",
        "ocr_pending", "kyc_compliance_pending", "kra_verification_pending",
        "bank_verification_pending", "fatca_verification_pending",
        "gmail_verification_pending", "truecaller_verification_pending",
        "aadhaar_pan_link_pending"
    ]
    with get_connection() as conn:
        df[columns].to_sql("onboarding", conn, if_exists="append", index=False)
    return len(df)
